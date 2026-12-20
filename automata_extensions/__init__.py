"""Extensions pédagogiques pour automata-lib 9.2.0 (sans la modifier).

Exemple::

    from automata_extensions import Language
    L = Language.from_regex("(a|b)*abb")
    L.accepts("aabb")          # True
"""

from .fa import ExtendedDFA, ExtendedFA, ExtendedGNFA, ExtendedNFA
from .grammar import Grammar, ParseTree
from .language import Language
from .regex import Regex, parse

__all__ = [
    "ExtendedFA", "ExtendedDFA", "ExtendedNFA", "ExtendedGNFA",
    "Language", "Regex", "parse", "Grammar", "ParseTree",
]
