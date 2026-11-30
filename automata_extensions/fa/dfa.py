"""DFA étendu."""

from typing import FrozenSet, Hashable

from automata.fa.dfa import DFA

from .base import ExtendedFA


class ExtendedDFA(ExtendedFA, DFA):
    """DFA with the extra algorithms of ``ExtendedFA``."""

    def _build_induced(self, keep: FrozenSet[Hashable]) -> "ExtendedDFA":
        """Build the sub-DFA induced by ``keep`` (transitions leaving it are dropped).

        The result may be partial, hence ``allow_partial=True``.
        """
        transitions = {
            state: {
                symbol: target
                for symbol, target in self.transitions.get(state, {}).items()
                if target in keep
            }
            for state in keep
        }
        return type(self)(
            states=keep,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=frozenset(self.final_states) & keep,
            allow_partial=True,
        )
