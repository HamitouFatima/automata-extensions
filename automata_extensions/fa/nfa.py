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
