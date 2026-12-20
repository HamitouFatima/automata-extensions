"""Algebra mixin: Myhill-Nerode classes, residual automaton, morphisms, syntactic monoid."""

from collections import deque
from typing import Dict, FrozenSet, Hashable, Iterable, List, Optional, Tuple
from ..._order import canon_repr

State = Hashable


class AlgebraMixin:
    """Algebraic objects attached to an automaton. No state, no ``__init__``."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # 59. Myhill-Nerode classes of the language (left quotients)
    # ------------------------------------------------------------------
    def _nerode_construction(self):
        """Explore the words in length-then-alphabetical order and group them by left quotient.

        Returns ``(classes, transitions)``: ``classes[i] = (representative, quotient)``
        and ``transitions[(i, a)] = j`` when the class of ``rep(i) + a`` is class j.
        Two quotients are compared as *languages* (``language_equals``), not by
        looking at the states.
        """
        self._require_symbol_labels("Myhill-Nerode classes")
        letters = sorted(self.input_symbols, key=canon_repr)
        classes: List[Tuple[str, object]] = [("", self.left_quotient_by_word(""))]
        transitions: Dict[Tuple[int, str], int] = {}
        pending = deque([0])
        while pending:
            index = pending.popleft()
            word = classes[index][0]
            for letter in letters:
                quotient = self.left_quotient_by_word(word + letter)
                found = next(
                    (i for i, (_, known) in enumerate(classes) if known.language_equals(quotient)),
                    None,
                )
                if found is None:
                    classes.append((word + letter, quotient))
                    found = len(classes) - 1
                    pending.append(found)
                transitions[(index, letter)] = found
        return classes, transitions

    def myhill_nerode_classes(self):
        """The classes of the Myhill-Nerode congruence of the language, as ``NerodeClass`` objects.

        Words u and v are in the same class iff ``u^-1 L = v^-1 L``. The classes
        are listed by increasing representative (shortest word, then alphabetical
        order). Their number is finite exactly when the language is regular, and
        it equals the number of states of the minimal complete DFA.

        Complexity
        ----------
        O(k * |Sigma| * k * C) where k is the number of classes and C the cost of
        one language comparison (exponential in the worst case: determinisation).

        References
        ----------
        Myhill (1957), Nerode (1958).
        """
        from ...algebra import NerodeClass

        classes, _ = self._nerode_construction()
        return tuple(
            NerodeClass(word, quotient, self.accepts_input(word)) for word, quotient in classes
        )

    def nerode_index(self) -> int:
        """Number of Myhill-Nerode classes (the index of the language)."""
        return len(self._nerode_construction()[0])

    # ------------------------------------------------------------------
    # 60. Residual automaton
    # ------------------------------------------------------------------
    def residual_automaton(self):
        """The residual automaton: states are the left quotients of the language.

        State ``u`` stands for ``u^-1 L`` (named by its shortest word, ``ε`` for L
        itself). It is final when it contains the empty word, and reading ``a``
        goes from ``u^-1 L`` to ``(ua)^-1 L``. It is the minimal complete DFA,
        built from the language without looking at states equivalence.

        Complexity
        ----------
        Same as ``myhill_nerode_classes``.

        References
        ----------
        Hopcroft, Motwani & Ullman; Brzozowski (1964).
        """
        from ..dfa import ExtendedDFA  # imported here: avoids a circular import

        classes, moves = self._nerode_construction()
        names = [word or "ε" for word, _ in classes]
        transitions = {name: {} for name in names}
        for (index, letter), target in moves.items():
            transitions[names[index]][letter] = names[target]
        return ExtendedDFA(
            states=frozenset(names),
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=names[0],
            final_states=frozenset(names[i] for i, (word, _) in enumerate(classes) if self.accepts_input(word)),
        )

    # ------------------------------------------------------------------
    # 61. Morphisms and quotients
    # ------------------------------------------------------------------
    def _check_partition(self, partition) -> List[FrozenSet[State]]:
        """Validate a partition of the states and return its blocks in a stable order."""
        blocks = [frozenset(block) for block in partition]
        seen: set = set()
        for block in blocks:
            if not block:
                raise ValueError("a block of the partition cannot be empty")
            unknown = block - frozenset(self.states)
            if unknown:
                raise ValueError(f"unknown states in the partition: {sorted(unknown, key=canon_repr)}")
            if block & seen:
                raise ValueError("a state belongs to two blocks")
            seen |= block
        missing = frozenset(self.states) - seen
        if missing:
            raise ValueError(f"the partition must cover every state; missing: {sorted(missing, key=canon_repr)}")
        return sorted(blocks, key=lambda block: sorted(canon_repr(state) for state in block))

    def is_congruence(self, partition: Iterable[Iterable[State]]) -> bool:
        """True if merging the blocks gives an equivalent automaton (a *congruence*).

        Two conditions: every block contains only final states or only
        non-final states, and for each block and each symbol the successors of
        its states fall into a single block.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        blocks = self._check_partition(partition)
        block_of = {state: number for number, block in enumerate(blocks) for state in block}
        finals = self._final_states()
        edges = self._edges()
        for number, block in enumerate(blocks):
            if len({state in finals for state in block}) > 1:
                return False
            targets: Dict[object, set] = {}
            for source, target, symbol in edges:
                if source in block:
                    targets.setdefault(symbol, set()).add(block_of[target])
            if any(len(found) > 1 for found in targets.values()):
                return False
        return True

    def quotient_by(self, partition: Iterable[Iterable[State]]):
        """Merge the states of each block: returns ``(quotient automaton, projection)``.

        States of the quotient are the blocks (frozensets). There is an edge
        ``B --a--> C`` when some state of B has an edge ``--a-->`` to a state
        of C, and a block is final when it contains a final state. The result
        is a DFA when this stays deterministic, an NFA otherwise. The
        projection maps each state to its block; it is a morphism, and the
        language is unchanged exactly when the partition is a congruence.

        Raises
        ------
        ValueError
            If the blocks are not a partition of the set of states.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        from ..dfa import ExtendedDFA  # imported here: avoids a circular import
        from ..nfa import ExtendedNFA

        self._require_symbol_labels("quotient_by")
        blocks = self._check_partition(partition)
        block_of = {state: block for block in blocks for state in block}
        rows: Dict[FrozenSet[State], Dict[object, set]] = {block: {} for block in blocks}
        has_epsilon = False
        for source, target, symbol in self._edges():
            has_epsilon = has_epsilon or self._is_epsilon(symbol)
            rows[block_of[source]].setdefault(symbol, set()).add(block_of[target])
        finals = frozenset(block for block in blocks if block & self._final_states())
        initial = block_of[self.initial_state]
        deterministic = not has_epsilon and all(len(t) == 1 for row in rows.values() for t in row.values())
        if deterministic:
            automaton = ExtendedDFA(
                states=frozenset(blocks),
                input_symbols=self.input_symbols,
                transitions={b: {s: next(iter(t)) for s, t in row.items()} for b, row in rows.items()},
                initial_state=initial,
                final_states=finals,
                allow_partial=True,
            )
        else:
            automaton = ExtendedNFA(
                states=frozenset(blocks),
                input_symbols=self.input_symbols,
                transitions={b: {s: frozenset(t) for s, t in row.items()} for b, row in rows.items()},
                initial_state=initial,
                final_states=finals,
            )
        return automaton, dict(block_of)

    def is_morphism(self, mapping: Dict[State, State], other, strong: bool = False) -> bool:
        """True if ``mapping`` is an automaton morphism from ``self`` to ``other``.

        A morphism sends the initial state to the initial state, every edge
        ``p --a--> q`` to an edge ``h(p) --a--> h(q)`` of ``other``, and final
        states to final states. It is *strong* when moreover ``q`` is final
        exactly when ``h(q)`` is (a strong morphism preserves the language).
        The mapping must be defined on every accessible state; other states
        are ignored.

        Raises
        ------
        ValueError
            If the alphabets differ, the mapping misses an accessible state, or
            sends a state outside ``other``.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._check_operand(other)
        if not set(mapping) <= set(self.states):
            raise ValueError("the mapping is defined on unknown states")
        if not self.accessible_states() <= set(mapping):
            raise ValueError("the mapping must be defined on every accessible state")
        if not set(mapping.values()) <= set(other.states):
            raise ValueError("the mapping sends a state outside the target automaton")
        if mapping[self.initial_state] != other.initial_state:
            return False
        available = set(other._edges())
        if any((mapping[s], mapping[t], a) not in available
               for s, t, a in self._edges() if s in mapping and t in mapping):
            return False
        mine, theirs = self._final_states(), other._final_states()
        for state in mapping:
            if state in mine and mapping[state] not in theirs:
                return False
            if strong and state not in mine and mapping[state] in theirs:
                return False
        return True

    def find_morphism(self, other, strong: bool = True) -> Optional[Dict[State, State]]:
        """The morphism from ``self`` to ``other`` (deterministic automata), or None.

        In a deterministic automaton the image of a state is forced by the
        initial state and the transitions, so a simultaneous breadth-first
        search finds the only candidate or detects a conflict. The result is
        defined on the accessible states of ``self``.

        Raises
        ------
        NotImplementedError
            If an automaton is not deterministic.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        self._check_operand(other)
        if not (self.is_deterministic() and other.is_deterministic()):
            raise NotImplementedError("find_morphism needs deterministic automata")

        def rows(automaton):
            table: Dict[State, Dict[object, State]] = {}
            for source, target, symbol in automaton._edges():
                table.setdefault(source, {})[symbol] = target
            return table

        rows_mine, rows_theirs = rows(self), rows(other)
        mine_finals, their_finals = self._final_states(), other._final_states()
        mapping = {self.initial_state: other.initial_state}
        queue = deque([self.initial_state])
        while queue:
            state = queue.popleft()
            image = mapping[state]
            if state in mine_finals and image not in their_finals:
                return None
            if strong and state not in mine_finals and image in their_finals:
                return None
            for symbol, target in sorted(rows_mine.get(state, {}).items(), key=canon_repr):
                if symbol not in rows_theirs.get(image, {}):
                    return None
                wanted = rows_theirs[image][symbol]
                if target in mapping:
                    if mapping[target] != wanted:
                        return None
                else:
                    mapping[target] = wanted
                    queue.append(target)
        return mapping

    # ------------------------------------------------------------------
    # 62. Syntactic monoid
    # ------------------------------------------------------------------
    def syntactic_monoid(self):
        """The syntactic monoid of the language (transition monoid of the minimal DFA).

        Every word w defines a transformation of the states q -> delta(q, w).
        Starting from the identity (empty word) we multiply by each letter
        until no new transformation appears; each one is named by the shortest
        word that produces it. The product of two elements is the
        transformation of the concatenation.

        Complexity
        ----------
        O(m * |Sigma| * n + m^2 * n) with n states in the minimal DFA and m
        elements; m can be as large as n^n in the worst case.

        References
        ----------
        Schützenberger (1965); Pin, Mathematical foundations of automata theory.
        """
        from ...algebra import SyntacticMonoid

        dfa = self.minimize()
        states = sorted(dfa.states, key=canon_repr)
        position = {state: number for number, state in enumerate(states)}
        letters = tuple(sorted(dfa.input_symbols, key=canon_repr))
        table = {(s, a): t for s, t, a in dfa._edges()}
        step = {
            letter: tuple(position[table[(state, letter)]] for state in states)
            for letter in letters
        }
        identity = tuple(range(len(states)))
        index_of = {identity: 0}
        words = [""]
        elements = [identity]
        pending = deque([identity])
        while pending:                                   # breadth-first: shortest words first
            current = pending.popleft()
            for letter in letters:
                following = tuple(step[letter][current[q]] for q in range(len(states)))
                if following not in index_of:
                    index_of[following] = len(elements)
                    elements.append(following)
                    words.append(words[index_of[current]] + letter)
                    pending.append(following)
        size = len(elements)
        products = tuple(
            tuple(
                index_of[tuple(elements[j][elements[i][q]] for q in range(len(states)))]
                for j in range(size)
            )
            for i in range(size)
        )
        initial = position[dfa.initial_state]
        finals = {position[state] for state in dfa._final_states()}
        return SyntacticMonoid(
            letters=letters,
            elements=tuple(word or "ε" for word in words),
            table=products,
            accepting=frozenset(i for i, element in enumerate(elements) if element[initial] in finals),
            generators=tuple(index_of[step[letter]] for letter in letters),
        )
