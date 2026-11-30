from automata.fa.dfa import DFA
from automata.fa.fa import FA
from automata.fa.gnfa import GNFA
from automata.fa.nfa import NFA

from automata_extensions.fa.mixins.analyse import AnalyseMixin
from automata_extensions.fa.mixins.conversions import ConversionMixin
from automata_extensions.fa.mixins.grammaire import GrammaireMixin
from automata_extensions.fa.mixins.visualisation import VisualisationMixin


def test_no_name_clash_with_automata_lib():
    """Aucun nom de mixin ne doit masquer une méthode de automata-lib."""

    mixin_names = {
        name
        for mixin in (
            AnalyseMixin,
            ConversionMixin,
            GrammaireMixin,
            VisualisationMixin
        )
        for name in vars(mixin)
        if not name.startswith("__")
    }

    clashes = {
        name
        for name in mixin_names
        for base in (FA, DFA, NFA, GNFA)
        if hasattr(base, name)
    }

    assert clashes == set()