"""Automates de test partagés."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


@pytest.fixture
def dfa_chain():
    """q0 -a-> q1 -b-> q2 (boucle a) : tout est utile."""
    return ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {"a": "q2"}},
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_messy():
    """q3 inaccessible, q4 puits (accessible mais non coaccessible)."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3", "q4"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "q4"},
            "q1": {"a": "q2"},
            "q2": {"a": "q2"},
            "q3": {"a": "q2"},
            "q4": {"a": "q4"},
        },
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_empty_language():
    """Un seul état, aucun état final : langage vide."""
    return ExtendedDFA(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}},
        initial_state="q0",
        final_states=set(),
    )


@pytest.fixture
def nfa_epsilon():
    """q0 -ε-> q1 -a-> q2 ; q3 -a-> q2 est inaccessible."""
    return ExtendedNFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a"},
        transitions={
            "q0": {"": {"q1"}},
            "q1": {"a": {"q2"}},
            "q2": {},
            "q3": {"a": {"q2"}},
        },
        initial_state="q0",
        final_states={"q2"},
    )


@pytest.fixture
def dfa_cycle():
    """Cycle q0 -a-> q1 -a-> q2 -a-> q0, puis q2 -b-> q3 (final)."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1"},
            "q1": {"a": "q2"},
            "q2": {"a": "q0", "b": "q3"},
            "q3": {},
        },
        initial_state="q0",
        final_states={"q3"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_finite():
    """Langage {ab} ; q3 est un puits avec boucle, mais pas utile."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "q3"},
            "q1": {"b": "q2"},
            "q2": {},
            "q3": {"a": "q3", "b": "q3"},
        },
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_unreachable_final():
    """L'état final q1 est inaccessible : langage vide."""
    return ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )


@pytest.fixture
def nfa_eps_cycle():
    """Cycle d'ε-transitions q0 <-> q1, puis q1 -a-> q2 : langage {a}, fini."""
    return ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={
            "q0": {"": {"q1"}},
            "q1": {"": {"q0"}, "a": {"q2"}},
            "q2": {},
        },
        initial_state="q0",
        final_states={"q2"},
    )
