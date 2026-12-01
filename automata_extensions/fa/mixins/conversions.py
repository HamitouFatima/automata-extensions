"""Conversion mixin: transformations that build a new automaton."""


class ConversionMixin:
    """Completion (lot 2). No state, no ``__init__``."""

    __slots__ = ()

    def _fresh_state(self, base: str = "sink"):
        """A state name that is not already used (``sink``, ``sink_1``, ...)."""
        candidate, number = base, 0
        while candidate in self.states:
            number += 1
            candidate = f"{base}_{number}"
        return candidate

    def complete(self):
        """New complete automaton (a sink state absorbs the missing transitions).

        If the automaton is already complete it is returned as is (automata
        are immutable, so sharing it is safe). The language is unchanged.

        Complexity
        ----------
        O(|Q| * |Sigma| + |E|).
        """
        self._require_symbol_labels("complete")
        if self.is_complete():
            return self
        return self._build_completed(self._fresh_state("sink"))

    def _build_completed(self, sink):
        """Build the completed automaton (specialised in DFA and NFA)."""
        raise NotImplementedError(
            f"{type(self).__name__} does not implement completion yet"
        )
