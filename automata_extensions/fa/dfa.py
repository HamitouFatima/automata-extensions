"""DFA étendu."""

from typing import TYPE_CHECKING, FrozenSet, Hashable

from automata.fa.dfa import DFA

from .base import ExtendedFA
if TYPE_CHECKING:  # pragma: no cover
    from .nfa import ExtendedNFA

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

    def _build_completed(self, sink: Hashable) -> "ExtendedDFA":
        """Add the ``sink`` state; every missing transition goes to it."""
        transitions = {}
        for state in self.states:
            row = dict(self.transitions.get(state, {}))
            for symbol in self.input_symbols:
                row.setdefault(symbol, sink)
            transitions[state] = row
        transitions[sink] = {symbol: sink for symbol in self.input_symbols}
        return type(self)(
            states=frozenset(self.states) | {sink},
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=frozenset(self.final_states),
        )

    def complement(self) -> "ExtendedDFA":
        """DFA recognising the complement language.

        Steps: (1) complete the DFA (forgetting this is the classic mistake),
        (2) swap final and non-final states.

        Note: this deliberately replaces ``DFA.complement`` of automata-lib
        (which also minimises); here we keep the textbook algorithm.

        Complexity
        ----------
        O(|Q| * |Sigma| + |E|).
        """
        completed = self.complete()
        return type(self)(
            states=completed.states,
            input_symbols=completed.input_symbols,
            transitions=completed.transitions,
            initial_state=completed.initial_state,
            final_states=frozenset(completed.states) - frozenset(completed.final_states),
        )

    def _build_determinized(self) -> "ExtendedDFA":
        """A DFA is already deterministic: returned as is (not completed)."""
        return self

    def to_nfa(self) -> "ExtendedNFA":
        """The same automaton as an ``ExtendedNFA`` (every target becomes a singleton).

        Complexity
        ----------
        O(|Q| * |Sigma|).
        """
        from .nfa import ExtendedNFA  # imported here: avoids a circular import

        return ExtendedNFA.from_dfa(self)
