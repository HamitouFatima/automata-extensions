"""GNFA étendu (construction d'un sous-automate : lot ultérieur)."""

from automata.fa.gnfa import GNFA

from .base import ExtendedFA


class ExtendedGNFA(ExtendedFA, GNFA):
    """GNFA with the extra algorithms of ``ExtendedFA``.

    ``_build_induced`` is not specialised yet, so ``trim()`` is unavailable
    on a GNFA for now (the read-only analyses work). Methods that need
    symbol labels (``is_complete``, ``complete``, ``is_infinite``) raise
    NotImplementedError: GNFA edges are labelled by regular expressions.
    """

    _labels_are_symbols = False
