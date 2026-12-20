"""Relations mixin: product, inclusion, equality, isomorphism, universality.

The language relations work on DFAs *and* NFAs: the operands are first
determinised and completed, so that the product construction is correct for
every combination (see ``_comparable``).
"""

from ..._order import canon_repr
from collections import deque
from typing import Callable, Optional


class RelationsMixin:
    """Relations between two automata. No state, no ``__init__``."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # Preparation of the operands
    # ------------------------------------------------------------------
    def _check_operand(self, other):
        """Check that ``other`` can be combined with this automaton.

        Raises
        ------
        TypeError
            If ``other`` is not an extended automaton.
        ValueError
            If the alphabets differ (combining them would be meaningless).
        """
        from ..base import ExtendedFA  # imported here: avoids a circular import

        if not isinstance(other, ExtendedFA):
            raise TypeError(
                "the other automaton must be an ExtendedDFA / ExtendedNFA, "
                f"not {type(other).__name__}"
            )
        self._require_symbol_labels("operations between automata")
        other._require_symbol_labels("operations between automata")
        if frozenset(self.input_symbols) != frozenset(other.input_symbols):
            raise ValueError(
                "the automata must have the same alphabet: "
                f"{sorted(self.input_symbols, key=canon_repr)} != "
                f"{sorted(other.input_symbols, key=canon_repr)}"
            )

    def _comparable(self, other):
        """Return (self, other) as complete DFAs over the same alphabet."""
        self._check_operand(other)
        return self.determinize().complete(), other.determinize().complete()

    # ------------------------------------------------------------------
    # 23. Cartesian product (lazy: only accessible pairs are built)
    # ------------------------------------------------------------------
    def product(self, other, accept: Callable[[bool, bool], bool]):
        """Lazy cartesian product of two automata, as a complete DFA.

        States are pairs ``(p, q)``; only the pairs accessible from
        ``(initial, initial)`` are created (breadth-first search). A pair is
        final when ``accept(p is final, q is final)`` is true, so the same
        construction gives the intersection (``and``), the union (``or``),
        the difference (``a and not b``) or the symmetric difference (``!=``).

        Parameters
        ----------
        other : ExtendedFA
            Automaton over the same alphabet.
        accept : callable
            Function (bool, bool) -> bool deciding which pairs are final.

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|) in the worst case (both operands completed).

        References
        ----------
        Hopcroft, Motwani & Ullman, product construction.
        """
        from ..dfa import ExtendedDFA  # imported here: avoids a circular import

        left, right = self._comparable(other)
        symbols = sorted(left.input_symbols, key=canon_repr)
        start = (left.initial_state, right.initial_state)
        seen = {start}
        pending = deque([start])
        transitions = {}
        while pending:
            pair = pending.popleft()
            first, second = pair
            row = {}
            for symbol in symbols:
                following = (
                    left.transitions[first][symbol],
                    right.transitions[second][symbol],
                )
                row[symbol] = following
                if following not in seen:
                    seen.add(following)
                    pending.append(following)
            transitions[pair] = row
        finals = frozenset(
            pair
            for pair in seen
            if accept(pair[0] in left.final_states, pair[1] in right.final_states)
        )
        return ExtendedDFA(
            states=frozenset(seen),
            input_symbols=left.input_symbols,
            transitions=transitions,
            initial_state=start,
            final_states=finals,
        )

    # ------------------------------------------------------------------
    # 24. Inclusion
    # ------------------------------------------------------------------
    def inclusion_counterexample(self, other) -> Optional[str]:
        """Shortest word of L(self) that is not in L(other), or None.

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.product(other, lambda a, b: a and not b).shortest_word()

    def language_subset(self, other) -> bool:
        """True if L(self) is included in L(other).

        L1 is included in L2 iff L1 minus L2 is empty, i.e. the product with
        accepting pairs (final, non final) has an empty language.

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.inclusion_counterexample(other) is None

    def language_disjoint(self, other) -> bool:
        """True if L(self) and L(other) have no common word.

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.product(other, lambda a, b: a and b).is_empty()

    # ------------------------------------------------------------------
    # 25. Equality
    # ------------------------------------------------------------------
    def language_equals(self, other) -> bool:
        """True if both automata recognise the same language (double inclusion).

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.language_subset(other) and other.language_subset(self)

    def distinguishing_word(self, other) -> Optional[str]:
        """Shortest word accepted by exactly one of the two automata, or None.

        Useful as a counter-example when two automata are not equivalent.

        Complexity
        ----------
        O(|Q1| * |Q2| * |Sigma|).
        """
        return self.product(other, lambda a, b: a != b).shortest_word()

    # ------------------------------------------------------------------
    # 26. Isomorphism
    # ------------------------------------------------------------------
    def is_isomorphic(self, other) -> bool:
        """True if the accessible parts are equal up to a renaming of the states.

        Both automata must be deterministic. A simultaneous breadth-first
        search from the initial states builds the only possible renaming and
        checks that it respects final states and transitions. Different
        alphabets give False. States that are not accessible are ignored.

        Raises
        ------
        NotImplementedError
            If one of the automata is not deterministic (graph isomorphism
            for NFAs is a much harder problem).

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        from ..base import ExtendedFA  # imported here: avoids a circular import

        if not isinstance(other, ExtendedFA):
            raise TypeError("the other automaton must be an extended automaton")
        if not (self.is_deterministic() and other.is_deterministic()):
            raise NotImplementedError("is_isomorphic needs deterministic automata")
        if frozenset(self.input_symbols) != frozenset(other.input_symbols):
            return False

        def rows(automaton):
            table = {}
            for source, target, symbol in automaton._edges():
                table.setdefault(source, {})[symbol] = target
            return table

        rows_self, rows_other = rows(self), rows(other)
        finals_self = self._final_states()
        finals_other = other._final_states()
        mapping = {self.initial_state: other.initial_state}
        inverse = {other.initial_state: self.initial_state}
        queue = deque([self.initial_state])
        while queue:
            mine = queue.popleft()
            theirs = mapping[mine]
            if (mine in finals_self) != (theirs in finals_other):
                return False
            row_mine, row_theirs = rows_self.get(mine, {}), rows_other.get(theirs, {})
            if set(row_mine) != set(row_theirs):
                return False
            for symbol in sorted(row_mine, key=canon_repr):
                next_mine, next_theirs = row_mine[symbol], row_theirs[symbol]
                if next_mine in mapping:
                    if mapping[next_mine] != next_theirs:
                        return False
                else:
                    if next_theirs in inverse:
                        return False
                    mapping[next_mine] = next_theirs
                    inverse[next_theirs] = next_mine
                    queue.append(next_mine)
        return True

    # ------------------------------------------------------------------
    # 38. Universal language
    # ------------------------------------------------------------------
    def is_universal(self) -> bool:
        """True if the automaton accepts every word over its alphabet.

        Complement of the (determinised, completed) automaton, then emptiness
        test: the language is universal iff its complement is empty.

        Complexity
        ----------
        O(|Q| * |Sigma| + |E|) for a DFA (exponential for an NFA, because of
        the determinisation).
        """
        return self.determinize().complement().is_empty()
