"""Tests des fonctionnalités d'analyse des automates."""

import pytest

from automata_extensions.fa import ExtendedDFA


# --- Parcours et transitions ---

def test_edges_format(dfa_messy):
    """Vérifie le format des transitions."""
    edges = set(dfa_messy._edges())
    assert ("q0", "q1", "a") in edges
    assert ("q4", "q4", "a") in edges
    assert len(edges) == 6


def test_bfs_order(dfa_messy):
    assert dfa_messy.bfs() == ("q0", "q1", "q4", "q2")


def test_dfs_iterative_and_recursive_agree(dfa_messy):
    expected = ("q0", "q1", "q2", "q4")
    assert dfa_messy.dfs_iterative() == expected
    assert dfa_messy.dfs_recursive() == expected


def test_traversal_from_given_state(dfa_messy):
    assert dfa_messy.bfs("q3") == ("q3", "q2")


def test_unknown_start_raises(dfa_messy):
    with pytest.raises(ValueError):
        dfa_messy.bfs("zzz")


# --- Accessibilité et coaccessibilité ---

def test_accessible_states(dfa_messy):
    assert dfa_messy.accessible_states() == frozenset({"q0", "q1", "q2", "q4"})


def test_reachable_from(dfa_messy):
    assert dfa_messy.reachable_from("q1") == frozenset({"q1", "q2"})


def test_is_accessible(dfa_messy):
    assert dfa_messy.is_accessible("q4")
    assert not dfa_messy.is_accessible("q3")


def test_coaccessible_states(dfa_messy):
    assert dfa_messy.coaccessible_states() == frozenset({"q0", "q1", "q2", "q3"})


def test_is_coaccessible(dfa_messy):
    assert dfa_messy.is_coaccessible("q3")
    assert not dfa_messy.is_coaccessible("q4")


def test_useful_states(dfa_messy):
    assert dfa_messy.useful_states() == frozenset({"q0", "q1", "q2"})


# --- Émondage ---

def test_trim_removes_useless_states(dfa_messy):
    trimmed = dfa_messy.trim()
    assert isinstance(trimmed, ExtendedDFA)
    assert trimmed.states == frozenset({"q0", "q1", "q2"})
    assert trimmed.final_states == frozenset({"q2"})
    assert trimmed.accepts_input("aaa")
    assert not trimmed.accepts_input("b")


def test_trim_does_not_modify_original(dfa_messy):
    trimmed = dfa_messy.trim()
    assert trimmed is not dfa_messy
    assert len(dfa_messy.states) == 5


def test_is_trim(dfa_messy, dfa_chain):
    assert not dfa_messy.is_trim()
    assert dfa_messy.trim().is_trim()
    assert dfa_chain.is_trim()


def test_empty_language(dfa_empty_language):
    assert dfa_empty_language.useful_states() == frozenset()
    trimmed = dfa_empty_language.trim()
    assert trimmed.states == frozenset({"q0"})
    assert not trimmed.is_trim()


def test_induced_subautomaton_needs_initial_state(dfa_messy):
    with pytest.raises(ValueError):
        dfa_messy.induced_subautomaton({"q1", "q2"})


def test_induced_subautomaton_unknown_state(dfa_messy):
    with pytest.raises(ValueError):
        dfa_messy.induced_subautomaton({"q0", "zzz"})


def test_nfa_accessibility_follows_epsilon(nfa_epsilon):
    assert nfa_epsilon.accessible_states() == frozenset({"q0", "q1", "q2"})
    assert nfa_epsilon.coaccessible_states() == frozenset({"q0", "q1", "q2", "q3"})


def test_nfa_trim(nfa_epsilon):
    trimmed = nfa_epsilon.trim()
    assert trimmed.states == frozenset({"q0", "q1", "q2"})
    assert trimmed.accepts_input("a")


# --- Composantes fortement connexes ---

def test_scc_with_a_cycle(dfa_cycle):
    assert dfa_cycle.strongly_connected_components() == frozenset(
        {frozenset({"q0", "q1", "q2"}), frozenset({"q3"})}
    )


def test_scc_all_singletons(dfa_messy):
    assert dfa_messy.strongly_connected_components() == frozenset(
        frozenset({state}) for state in dfa_messy.states
    )


# --- Détection des cycles ---

def test_has_cycle(dfa_cycle, dfa_chain, dfa_finite):
    assert dfa_cycle.has_cycle()
    assert dfa_chain.has_cycle()
    assert dfa_finite.has_cycle()


def test_has_cycle_from_is_restricted_to_reachable_part(dfa_finite):
    assert dfa_finite.has_cycle_from("q0")
    assert not dfa_finite.has_cycle_from("q1")


def test_has_cycle_unknown_state(dfa_finite):
    with pytest.raises(ValueError):
        dfa_finite.has_cycle_from("zzz")


# --- Langage vide ---

def test_is_empty(dfa_empty_language, dfa_unreachable_final, dfa_messy):
    assert dfa_empty_language.is_empty()
    assert dfa_unreachable_final.is_empty()
    assert not dfa_messy.is_empty()


# --- Langage fini et infini ---

def test_is_infinite(dfa_cycle, dfa_messy):
    assert dfa_cycle.is_infinite()
    assert dfa_messy.is_infinite()


def test_is_finite_ignores_useless_cycle(dfa_finite):
    assert dfa_finite.is_finite()
    assert not dfa_finite.is_infinite()


def test_empty_language_is_finite(dfa_empty_language):
    assert dfa_empty_language.is_finite()


def test_epsilon_cycle_does_not_make_language_infinite(nfa_eps_cycle):
    assert nfa_eps_cycle.has_cycle()
    assert nfa_eps_cycle.is_finite()


# --- Prédécesseurs et ancêtres ---

def test_predecessors(dfa_messy):
    assert dfa_messy.direct_predecessors("q2") == frozenset({"q1", "q2", "q3"})
    assert dfa_messy.direct_predecessors("q0") == frozenset()


def test_ancestors(dfa_messy):
    assert dfa_messy.ancestors("q2") == frozenset({"q0", "q1", "q2", "q3"})


# --- Reconnaissance et trace ---

def test_accepts(dfa_messy):
    assert dfa_messy.accepts("aaa")
    assert not dfa_messy.accepts("b")


def test_trace_dfa(dfa_messy):
    assert dfa_messy.trace("aaa") == ("q0", "q1", "q2", "q2")


def test_trace_stops_when_blocked(dfa_messy):
    assert dfa_messy.trace("ab") == ("q0", "q1")


def test_trace_nfa(nfa_epsilon):
    assert nfa_epsilon.trace("a")[-1] == frozenset({"q2"})
