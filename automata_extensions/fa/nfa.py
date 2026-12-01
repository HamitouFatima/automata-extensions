"""NFA étendu."""

from typing import FrozenSet, Hashable

from automata.fa.nfa import NFA

from .base import ExtendedFA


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
