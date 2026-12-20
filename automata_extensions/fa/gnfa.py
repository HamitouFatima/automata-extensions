"""GNFA étendu."""

from typing import TYPE_CHECKING, FrozenSet, Hashable

from automata.fa.gnfa import GNFA

from .base import ExtendedFA

if TYPE_CHECKING:  # pragma: no cover
    from .dfa import ExtendedDFA
    from .nfa import ExtendedNFA


class ExtendedGNFA(ExtendedFA, GNFA):
    """GNFA with the extra algorithms of ``ExtendedFA``.

    The read-only analyses (traversals, accessibility, ``trim`` ...) work.
    Methods that need symbol labels (``is_complete``, ``complete``,
    ``is_infinite``, ``determinize``...) raise NotImplementedError: GNFA edges
    are labelled by regular expressions. Convert first with ``to_nfa()`` or
    ``to_dfa()``, which work.
    """

    _labels_are_symbols = False

    def _build_induced(self, keep: FrozenSet[Hashable]) -> "ExtendedGNFA":
        """Sub-GNFA induced by ``keep``, which must contain the initial and the final state.

        A GNFA has no edge into its initial state nor out of its final state,
        and a (possibly ``None``) label for every other pair of states.
        """
        if self.final_state not in keep:
            raise ValueError("the final state must belong to the sub-automaton")
        transitions = {
            source: {
                target: self.transitions[source][target]
                for target in keep
                if target != self.initial_state
            }
            for source in keep
            if source != self.final_state
        }
        return type(self)(
            states=keep,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_state=self.final_state,
        )

    def trim(self) -> "ExtendedGNFA":
        """New GNFA restricted to its useful states (the initial and final states are always kept).

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return self.induced_subautomaton(
            self.useful_states() | {self.initial_state, self.final_state}
        )

    def _library_regex(self):
        """The string given by automata-lib (``None`` = empty language, ``""`` = empty word)."""
        return GNFA.to_regex(self)

    def to_nfa(self) -> "ExtendedNFA":
        """Equivalent ``ExtendedNFA``, built by ``NFA.from_regex`` on the regex of the GNFA.

        Complexity
        ----------
        Cost of the regex computation of automata-lib, then linear.
        """
        from .nfa import ExtendedNFA  # imported here: avoids a circular import

        text = self._library_regex()
        if text is None:                                   # empty language
            return ExtendedNFA(
                states=frozenset({"q0"}),
                input_symbols=self.input_symbols,
                transitions={"q0": {}},
                initial_state="q0",
                final_states=frozenset(),
            )
        return ExtendedNFA.from_regex(text, input_symbols=self.input_symbols)

    def to_dfa(self) -> "ExtendedDFA":
        """Equivalent complete ``ExtendedDFA`` (through ``to_nfa``)."""
        return self.to_nfa().determinize()

    def to_gnfa(self) -> "ExtendedGNFA":
        """A GNFA is already a GNFA: returned as is."""
        return self

    def to_regex(self, method: str = "gnfa"):
        """Regular expression of the language, as a ``Regex`` object.

        ``method="gnfa"`` (default) parses the string computed by automata-lib;
        the other methods go through ``to_nfa()``. The string of automata-lib
        itself is ``GNFA.to_regex(gnfa)``.
        """
        from ..regex import EMPTY, EPSILON, parse

        if method == "gnfa":
            text = self._library_regex()
            if text is None:
                return EMPTY
            return parse(text) if text else EPSILON
        return self.to_nfa().to_regex(method)
