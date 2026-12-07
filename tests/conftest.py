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


@pytest.fixture
def nfa_eps_tail():
    """q0 -a-> q1 -ε-> q2 (final) : langage {a}, l'ε-transition est en fin de mot."""
    return ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={"q0": {"a": {"q1"}}, "q1": {"": {"q2"}}, "q2": {}},
        initial_state="q0",
        final_states={"q2"},
    )


@pytest.fixture
def nfa_ends_with_a():
    """Non déterministe : mots sur {a, b} qui se terminent par a."""
    return ExtendedNFA(
        states={"p", "q"},
        input_symbols={"a", "b"},
        transitions={"p": {"a": {"p", "q"}, "b": {"p"}}, "q": {}},
        initial_state="p",
        final_states={"q"},
    )


@pytest.fixture
def dfa_all():
    """Langage universel sur {a, b} : un seul état final qui boucle."""
    return ExtendedDFA(
        states={"s"},
        input_symbols={"a", "b"},
        transitions={"s": {"a": "s", "b": "s"}},
        initial_state="s",
        final_states={"s"},
    )


@pytest.fixture
def dfa_ends_with_a():
    """DFA complet : mots de {a, b} qui se terminent par a."""
    return ExtendedDFA(
        states={"s0", "s1"},
        input_symbols={"a", "b"},
        transitions={"s0": {"a": "s1", "b": "s0"}, "s1": {"a": "s1", "b": "s0"}},
        initial_state="s0",
        final_states={"s1"},
    )


@pytest.fixture
def dfa_renamed_chain():
    """dfa_chain avec les états renommés x, y, z (isomorphe)."""
    return ExtendedDFA(
        states={"x", "y", "z"},
        input_symbols={"a", "b"},
        transitions={"x": {"a": "y"}, "y": {"b": "z"}, "z": {"a": "z"}},
        initial_state="x",
        final_states={"z"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_chain_other_final():
    """Même structure que dfa_chain mais l'état final est q1 (non isomorphe)."""
    return ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {"a": "q2"}},
        initial_state="q0",
        final_states={"q1"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_parity():
    """Nombre pair de a, avec 4 états dont 2 inutiles (e0~e2 et o1~o3)."""
    return ExtendedDFA(
        states={"e0", "o1", "e2", "o3"},
        input_symbols={"a"},
        transitions={
            "e0": {"a": "o1"},
            "o1": {"a": "e2"},
            "e2": {"a": "o3"},
            "o3": {"a": "e0"},
        },
        initial_state="e0",
        final_states={"e0", "e2"},
    )


@pytest.fixture
def dfa_parity_small():
    """Même langage que dfa_parity, version minimale à 2 états."""
    return ExtendedDFA(
        states={"p0", "p1"},
        input_symbols={"a"},
        transitions={"p0": {"a": "p1"}, "p1": {"a": "p0"}},
        initial_state="p0",
        final_states={"p0"},
    )


@pytest.fixture
def dfa_prefix_closed():
    """Langage {ε, a, ab} : tous les états sont finaux."""
    return ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {}},
        initial_state="q0",
        final_states={"q0", "q1", "q2"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_not_prefix_closed():
    """Langage {ε} U b+ U {aa} : le mot aa est accepté mais pas son préfixe a."""
    return ExtendedDFA(
        states={"s0", "s1", "s2", "s3"},
        input_symbols={"a", "b"},
        transitions={
            "s0": {"a": "s1", "b": "s3"},
            "s1": {"a": "s2"},
            "s2": {},
            "s3": {"b": "s3"},
        },
        initial_state="s0",
        final_states={"s0", "s2", "s3"},
        allow_partial=True,
    )
@pytest.fixture
def dfa_one_b():
    """Mots de {a, b} contenant exactement un b (a* b a*)."""
    return ExtendedDFA(
        states={"s0", "s1", "dead"},
        input_symbols={"a", "b"},
        transitions={
            "s0": {"a": "s0", "b": "s1"},
            "s1": {"a": "s1", "b": "dead"},
            "dead": {"a": "dead", "b": "dead"},
        },
        initial_state="s0",
        final_states={"s1"},
    )


@pytest.fixture
def dfa_mod3():
    """Mots contenant un nombre de a multiple de 3."""
    return ExtendedDFA(
        states={"r0", "r1", "r2"},
        input_symbols={"a"},
        transitions={
            "r0": {"a": "r1"},
            "r1": {"a": "r2"},
            "r2": {"a": "r0"},
        },
        initial_state="r0",
        final_states={"r0"},
    )