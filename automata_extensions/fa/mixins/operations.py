"""Operations mixin: union, intersection, difference, concatenation, star, quotients.

All the operations take (or return) automata over the *same alphabet*.
The methods are named ``language_...`` because automata-lib already has
``union``, ``intersection``, ``left_quotient``... with other signatures,
which we do not want to hide.
"""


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
        from ..nfa import ExtendedNFA  # imported here: avoids a circular import

        self._require_symbol_labels("left_quotient_by_word")
        reached = self._states_after(word)
        start = self._fresh_state("start")
        rows = _rows(self)
        rows[start] = {"": set(reached)} if reached else {}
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
