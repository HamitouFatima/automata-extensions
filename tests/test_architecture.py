"""Contrôles d'architecture : aucun nom de mixin ne doit masquer automata-lib."""

from automata.fa.dfa import DFA
from automata.fa.fa import FA
from automata.fa.gnfa import GNFA
from automata.fa.nfa import NFA

from automata_extensions.fa.mixins.algebra import AlgebraMixin
from automata_extensions.fa.mixins.analyse import AnalyseMixin
from automata_extensions.fa.mixins.conversions import ConversionMixin
from automata_extensions.fa.mixins.grammaire import GrammaireMixin
from automata_extensions.fa.mixins.minimisation import MinimisationMixin
from automata_extensions.fa.mixins.operations import OperationsMixin
from automata_extensions.fa.mixins.relations import RelationsMixin
from automata_extensions.fa.mixins.simulation import SimulationMixin
from automata_extensions.fa.mixins.visualisation import VisualisationMixin

# Remplacements VOLONTAIRES de méthodes de automata-lib (documentés dans le README).
# "reverse" : NFA.reverse existe déjà ; notre version gère aussi les DFA.
# "to_regex" : GNFA.to_regex renvoie une chaîne ; la nôtre renvoie un objet Regex
#              (la chaîne de la bibliothèque reste accessible via GNFA.to_regex(gnfa)).
ALLOWED_OVERRIDES = {"reverse", "to_regex"}


def test_no_name_clash_with_automata_lib():
    """Aucun nom de mixin ne doit masquer une méthode de automata-lib."""
    mixin_names = {
        name
        for mixin in (
            AlgebraMixin,
            AnalyseMixin,
            ConversionMixin,
            RelationsMixin,
            MinimisationMixin,
            OperationsMixin,
            GrammaireMixin,
            SimulationMixin,
            VisualisationMixin,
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
    assert clashes <= ALLOWED_OVERRIDES, f"collisions non prévues : {clashes - ALLOWED_OVERRIDES}"
