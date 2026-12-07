"""A class of the Myhill-Nerode congruence of a language."""

from typing import Any, NamedTuple


class NerodeClass(NamedTuple):
    """One class of words for the Myhill-Nerode relation of a language L.

    Two words u and v are equivalent when no suffix tells them apart:
    ``uw`` is in L exactly when ``vw`` is in L, for every word w. Equivalently,
    their left quotients ``u^-1 L`` and ``v^-1 L`` are the same language.
    """

    representative: str      # the shortest word of the class (first in length-then-alphabetical order)
    quotient: Any            # the automaton of the left quotient u^-1 L
    is_final: bool           # True if the class is made of words of L (the empty word is in the quotient)

    @property
    def label(self) -> str:
        """The representative, written ``ε`` for the empty word."""
        return self.representative or "ε"
