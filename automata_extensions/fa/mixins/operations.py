"""Operations mixin: union, intersection, difference, concatenation, star, shuffle, quotients.

All the operations take (or return) automata over the *same alphabet*.
The methods are named ``language_...`` because automata-lib already has
``union``, ``intersection``, ``left_quotient``... with other signatures,
which we do not want to hide.
"""

from ..._order import canon_repr
from collections import deque


def _rows(automaton, tag=None):
    """Transition rows ``{state: {symbol: set(targets)}}``; states may be tagged."""
    name = (lambda state: state) if tag is None else (lambda state: (tag, state))
    rows = {name(state): {} for state in automaton.states}
    for source, target, symbol in automaton._edges():
        rows[name(source)].setdefault(symbol, set()).add(name(target))
    return rows


def _freeze(rows):
    """Same rows with frozensets, ready for the NFA constructor."""
    return {
        state: {symbol: frozenset(targets) for symbol, targets in row.items()}
        for state, row in rows.items()
    }


class OperationsMixin:
    """Operations on languages. No state, no ``__init__``."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # 42, 43, 44. Union, intersection, difference (product construction)
    # ------------------------------------------------------------------
    def language_union(self, other):
        """Complete DFA of L(self) union L(other) (product, one final state suffices).

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.product(other, lambda a, b: a or b)

    def language_intersection(self, other):
        """Complete DFA of L(self) intersection L(other) (both components final).

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.product(other, lambda a, b: a and b)

    def language_difference(self, other):
        """Complete DFA of L(self) minus L(other).

        Intersection of ``self`` with the complement of ``other`` (which is
        determinised and completed first, as the complement requires).

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|) for DFAs.
        """
        self._check_operand(other)
        return self.language_intersection(other.determinize().complement())

    def language_symmetric_difference(self, other):
        """Complete DFA of the words accepted by exactly one of the two automata.

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.product(other, lambda a, b: a != b)

    # ------------------------------------------------------------------
    # 45. Concatenation
    # ------------------------------------------------------------------
    def language_concatenation(self, other):
        """NFA of L(self) . L(other).

        The states of both automata are kept apart by tags ``(0, q)`` and
        ``(1, q)``. An epsilon transition goes from every final state of
        ``self`` to the initial state of ``other``; the final states are
        those of ``other``.

        Complexity
        ----------
        O(|Q1| + |Q2| + |E1| + |E2|).

        References
        ----------
        Hopcroft, Motwani & Ullman, closure properties.
        """
        from ..nfa import ExtendedNFA  # imported here: avoids a circular import

        self._check_operand(other)
        rows = _rows(self, 0)
        rows.update(_rows(other, 1))
        for final in self._final_states():
            rows[(0, final)].setdefault("", set()).add((1, other.initial_state))
        return ExtendedNFA(
            states=frozenset(rows),
            input_symbols=self.input_symbols,
            transitions=_freeze(rows),
            initial_state=(0, self.initial_state),
            final_states=frozenset((1, final) for final in other._final_states()),
        )

    # ------------------------------------------------------------------
    # 46. Kleene star
    # ------------------------------------------------------------------
    def language_star(self):
        """NFA of L(self)*.

        A new state ``start`` is both initial and final (so the empty word is
        accepted). It has an epsilon transition to the old initial state, and
        every old final state has an epsilon transition back to it.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        from ..nfa import ExtendedNFA  # imported here: avoids a circular import

        self._require_symbol_labels("language_star")
        start = self._fresh_state("start")
        rows = _rows(self)
        rows[start] = {"": {self.initial_state}}
        for final in self._final_states():
            rows[final].setdefault("", set()).add(start)
        return ExtendedNFA(
            states=frozenset(rows),
            input_symbols=self.input_symbols,
            transitions=_freeze(rows),
            initial_state=start,
            final_states=frozenset({start}),
        )

    # ------------------------------------------------------------------
    # Shuffle (interleaving of two languages)
    # ------------------------------------------------------------------
    def language_shuffle(self, other):
        """NFA of the shuffle of L(self) and L(other).

        The shuffle is the set of words obtained by interleaving a word ``u`` of
        the first language and a word ``v`` of the second one, each keeping the
        order of its own letters: ``shuffle(ab, c) = {abc, acb, cab}``.

        Product construction: a state is a pair ``(p, q)``; from it the
        automaton may *either* move the first component (``p --a--> p'`` gives
        ``(p, q) --a--> (p', q)``) *or* move the second one (``(p, q) --a--> (p, q')``),
        epsilon edges included. A pair is final when both components are.
        Only the pairs accessible from ``(initial, initial)`` are built.

        Parameters
        ----------
        other : ExtendedFA
            Automaton over the same alphabet.

        Raises
        ------
        TypeError, ValueError
            If ``other`` is not an extended automaton or the alphabets differ.

        Complexity
        ----------
        O(|Q1| * |Q2| * (|E1| + |E2|)) at worst (the product has |Q1| * |Q2| states).

        References
        ----------
        Hopcroft, Motwani & Ullman, closure properties; the shuffle of two
        regular languages is regular.
        """
        from ..nfa import ExtendedNFA  # imported here: avoids a circular import

        self._check_operand(other)
        first, second = _rows(self), _rows(other)
        start = (self.initial_state, other.initial_state)
        seen = {start}
        pending = deque([start])
        rows = {}
        while pending:
            pair = pending.popleft()
            left, right = pair
            row = {}
            for symbol, targets in first[left].items():          # the first automaton moves
                row.setdefault(symbol, set()).update((target, right) for target in targets)
            for symbol, targets in second[right].items():        # the second automaton moves
                row.setdefault(symbol, set()).update((left, target) for target in targets)
            rows[pair] = row
            for targets in row.values():
                for target in targets:
                    if target not in seen:
                        seen.add(target)
                        pending.append(target)
        left_finals, right_finals = self._final_states(), other._final_states()
        return ExtendedNFA(
            states=frozenset(seen),
            input_symbols=self.input_symbols,
            transitions=_freeze(rows),
            initial_state=start,
            final_states=frozenset(
                (p, q) for (p, q) in seen if p in left_finals and q in right_finals
            ),
        )

    # ------------------------------------------------------------------
    # 47. Left quotient by a word
    # ------------------------------------------------------------------
    def _states_after(self, word):
        """States reached after reading ``word`` (epsilon-closures included)."""
        letters = tuple(word)
        for letter in letters:
            if letter not in self.input_symbols:
                raise ValueError(f"symbol {letter!r} is not in the alphabet")
        closure = self._closure_function()
        moves = {}
        for source, target, symbol in self._edges():
            if not self._is_epsilon(symbol):
                moves.setdefault((source, symbol), set()).add(target)
        current = closure([self.initial_state])
        for letter in letters:
            reached = set()
            for state in current:
                reached |= moves.get((state, letter), set())
            current = closure(reached)
        return current

    def left_quotient_by_word(self, word):
        """NFA of ``{v : word . v in L}`` (the left quotient, or derivative, by a word).

        We compute the states reachable after reading ``word`` and make them
        the new initial states, through a fresh initial state ``start`` with
        epsilon transitions. If the word blocks the automaton, the result is
        the empty language.

        Parameters
        ----------
        word : str or tuple of symbols
            The word to cancel on the left.

        Complexity
        ----------
        O(|word| * (|Q| + |E|)).
        """
        self._require_symbol_labels("left_quotient_by_word")
        return self._with_initial_states(self._states_after(word))

    def _with_initial_states(self, sources):
        """NFA with the same edges whose initial states are ``sources``.

        An automaton has a single initial state, so a fresh state ``start`` is
        added with an epsilon edge to every state of ``sources`` (none if empty,
        which gives the empty language).
        """
        from ..nfa import ExtendedNFA  # imported here: avoids a circular import

        start = self._fresh_state("start")
        rows = _rows(self)
        rows[start] = {"": set(sources)} if sources else {}
        return ExtendedNFA(
            states=frozenset(rows),
            input_symbols=self.input_symbols,
            transitions=_freeze(rows),
            initial_state=start,
            final_states=self._final_states(),
        )

    # ------------------------------------------------------------------
    # 48. Right quotient by a word
    # ------------------------------------------------------------------
    def right_quotient_by_word(self, word):
        """NFA of ``{v : v . word in L}`` (the right quotient by a word).

        Dual construction: the right quotient of L by u is the mirror of the
        left quotient of the mirror of L by the mirror of u, i.e.
        ``reverse(left_quotient(reverse(L), reverse(u)))``.

        Complexity
        ----------
        O(|word| * (|Q| + |E|)).
        """
        letters = tuple(word)
        return self.reverse().left_quotient_by_word(letters[::-1]).reverse()

    # ------------------------------------------------------------------
    # Quotients by a language
    # ------------------------------------------------------------------
    def language_left_quotient(self, other):
        """NFA of ``{v : there is u in L(other) with u v in L(self)}`` (left quotient L(other)^-1 L(self)).

        Both automata are made deterministic and complete, then explored
        together (product, breadth-first). Every pair ``(p, q)`` reached with
        ``q`` final in ``other`` means that a word of ``other`` leads ``self``
        to ``p``: the answer starts from all these states ``p`` at once.

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|) for DFAs (plus determinisation for NFAs).
        """
        mine, theirs = self._comparable(other)
        symbols = sorted(mine.input_symbols, key=canon_repr)
        start = (mine.initial_state, theirs.initial_state)
        seen = {start}
        pending = deque([start])
        while pending:
            first, second = pending.popleft()
            for symbol in symbols:
                following = (mine.transitions[first][symbol], theirs.transitions[second][symbol])
                if following not in seen:
                    seen.add(following)
                    pending.append(following)
        sources = {p for (p, q) in seen if q in theirs.final_states}
        return mine._with_initial_states(sources)

    def language_right_quotient(self, other):
        """NFA of ``{u : there is v in L(other) with u v in L(self)}`` (right quotient L(self) L(other)^-1).

        Dual construction: the mirror of the left quotient of the mirrors.

        Complexity
        ----------
        Same as ``language_left_quotient``.
        """
        self._check_operand(other)
        return self.reverse().language_left_quotient(other.reverse()).reverse()
