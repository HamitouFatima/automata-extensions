"""GNFA étendu (construction d'un sous-automate : lot ultérieur)."""

from automata.fa.gnfa import GNFA

from .base import ExtendedFA


class ExtendedGNFA(ExtendedFA, GNFA):
    """GNFA with the extra algorithms of ``ExtendedFA``.

    ``_build_induced`` is not specialised yet, so ``trim()`` is unavailable
    on a GNFA for now (the read-only analyses work).
    """
