"""Classe commune à tous les automates finis étendus."""

from automata.fa.fa import FA

from .mixins.analyse import AnalyseMixin
from .mixins.algebra import AlgebraMixin
from .mixins.conversions import ConversionMixin
from .mixins.grammaire import GrammaireMixin
from .mixins.minimisation import MinimisationMixin
from .mixins.operations import OperationsMixin
from .mixins.relations import RelationsMixin
from .mixins.visualisation import VisualisationMixin
from .mixins.simulation import SimulationMixin


class ExtendedFA(
    AnalyseMixin,
    AlgebraMixin,
    ConversionMixin,
    RelationsMixin,
    MinimisationMixin,
    OperationsMixin,
    GrammaireMixin,
    SimulationMixin,
    VisualisationMixin,
    FA,
):
    """Finite automaton enriched with the mixins of this project.

    Algorithms written here work for DFA, NFA and GNFA at the same time.
    Only construction details (building a new automaton) are specialised
    in ``ExtendedDFA`` / ``ExtendedNFA`` / ``ExtendedGNFA``.
    """