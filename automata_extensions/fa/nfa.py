"""NFA étendu."""

from collections import deque
from typing import FrozenSet, Hashable

from automata.fa.nfa import NFA

from .base import ExtendedFA
from .._order import canon_repr
from typing import TYPE_CHECKING, FrozenSet, Hashable
if TYPE_CHECKING:  # pragma: no cover
    from .dfa import ExtendedDFA

class ExtendedNFA(ExtendedFA, NFA):
    """NFA with the extra algorithms of ``ExtendedFA``."""

    def _build_induced(self, keep: FrozenSet[Hashable]) -> "ExtendedNFA":
        """Build the sub-NFA induced by ``keep`` (epsilon edges are kept too)."""
        transitions = {}
        for state in keep:
            row = {}
            for symbol, targets in self.transitions.get(state, {}).items():
                kept = frozenset(targets) & keep
                if kept:
                    row[symbol] = kept
            transitions[state] = row
        return type(self)(
            states=keep,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=frozenset(self.final_states) & keep,
        )

    def _is_epsilon(self, symbol: object) -> bool:
        """In automata-lib the epsilon label of an NFA is the empty string."""
        return symbol == ""

    def _build_completed(self, sink: Hashable) -> "ExtendedNFA":
        """Add the ``sink`` state; missing (state, symbol) pairs lead to it."""
        transitions = {}
        for state in self.states:
            row = {
                symbol: frozenset(targets)
                for symbol, targets in self.transitions.get(state, {}).items()
            }
            for symbol in self.input_symbols:
                if not row.get(symbol):
                    row[symbol] = frozenset({sink})
            transitions[state] = row
        transitions[sink] = {symbol: frozenset({sink}) for symbol in self.input_symbols}
        return type(self)(
            states=frozenset(self.states) | {sink},
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=frozenset(self.final_states),
        )

    def _build_determinized(self) -> "ExtendedDFA":
        """Subset construction: one DFA state per accessible subset of states."""
        from .dfa import ExtendedDFA  # imported here: avoids a circular import

        closure = self._closure_function()
        moves = {}
        for source, target, symbol in self._edges():
            if not self._is_epsilon(symbol):
                moves.setdefault((source, symbol), set()).add(target)
        symbols = sorted(self.input_symbols, key=canon_repr)

        start = closure([self.initial_state])
        seen = {start}
        pending = deque([start])
        transitions = {}
        while pending:
            subset = pending.popleft()
            row = {}
            for symbol in symbols:
                reached = set()
                for state in subset:
                    reached |= moves.get((state, symbol), set())
                following = closure(reached)
                row[symbol] = following
                if following not in seen:
                    seen.add(following)
                    pending.append(following)
            transitions[subset] = row
        finals = frozenset(
            subset for subset in seen if subset & frozenset(self.final_states)
        )
        return ExtendedDFA(
            states=frozenset(seen),
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=start,
            final_states=finals,
        )

    def to_nfa(self) -> "ExtendedNFA":
        """An NFA is already an NFA: returned as is (automata are immutable)."""
        return self

    def complement(self) -> "ExtendedDFA":
        """DFA recognising the complement language.

        The NFA is determinised first (the subset construction gives a complete
        DFA), then final and non-final states are swapped.

        Complexity
        ----------
        Exponential in the worst case (determinisation).
        """
        return self.determinize().complement()

    def _build_without_epsilon(self) -> "ExtendedNFA":
        """delta'(q, a) = delta(closure(q), a); final if closure(q) meets F."""
        closure = self._closure_function()
        moves = {}
        for source, target, symbol in self._edges():
            if not self._is_epsilon(symbol):
                moves.setdefault((source, symbol), set()).add(target)
        transitions = {}
        for state in self.states:
            row = {}
            for symbol in self.input_symbols:
                reached = set()
                for other in closure([state]):
                    reached |= moves.get((other, symbol), set())
                if reached:
                    row[symbol] = frozenset(reached)
            transitions[state] = row
        finals = frozenset(
            state
            for state in self.states
            if closure([state]) & frozenset(self.final_states)
        )
        return type(self)(
            states=self.states,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=finals,
        )
