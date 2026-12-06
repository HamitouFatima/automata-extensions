"""Tests du lot 3 : déterminisme, ε-fermeture, déterminisation, suppression des ε, miroir."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


# --- 33. is_deterministic -----------------------------------------------------
def test_dfa_is_deterministic(dfa_messy):
    assert dfa_messy.is_deterministic()


def test_epsilon_makes_nfa_non_deterministic(nfa_epsilon):
    assert not nfa_epsilon.is_deterministic()


def test_two_targets_make_nfa_non_deterministic(nfa_ends_with_a):
    assert not nfa_ends_with_a.is_deterministic()


def test_deterministic_nfa():
    nfa = ExtendedNFA(
        states={"x", "y"},
        input_symbols={"a"},
        transitions={"x": {"a": {"y"}}, "y": {}},
        initial_state="x",
        final_states={"y"},
    )
    assert nfa.is_deterministic()


# --- 34. ε-fermeture -------------------------------------------------------------
def test_epsilon_closure_follows_epsilon_cycle(nfa_eps_cycle):
    assert nfa_eps_cycle.epsilon_closure("q0") == frozenset({"q0", "q1"})
    assert nfa_eps_cycle.epsilon_closure("q2") == frozenset({"q2"})


def test_epsilon_closure_of_set(nfa_eps_cycle):
    assert nfa_eps_cycle.epsilon_closure_of_set({"q0", "q2"}) == frozenset({"q0", "q1", "q2"})
    assert nfa_eps_cycle.epsilon_closure_of_set(set()) == frozenset()


def test_epsilon_closure_of_dfa_state_is_itself(dfa_messy):
    assert dfa_messy.epsilon_closure("q1") == frozenset({"q1"})


def test_epsilon_closure_unknown_state(nfa_eps_cycle):
    with pytest.raises(ValueError):
        nfa_eps_cycle.epsilon_closure("zzz")


# --- 35. déterminisation ---------------------------------------------------------------
def test_determinize_subset_construction(nfa_ends_with_a):
    dfa = nfa_ends_with_a.determinize()
    assert isinstance(dfa, ExtendedDFA)
    assert dfa.is_deterministic() and dfa.is_complete()
    assert len(dfa.states) == 2                       # {p} et {p, q}
    for word in ("a", "ba", "aba"):
        assert dfa.accepts_input(word)
    for word in ("", "b", "ab"):
        assert not dfa.accepts_input(word)


def test_determinize_handles_epsilon(nfa_epsilon):
    dfa = nfa_epsilon.determinize()
    assert len(dfa.states) == 3                       # {q0,q1}, {q2} et l'ensemble vide
    assert frozenset() in dfa.states
    assert dfa.accepts_input("a")
    assert not dfa.accepts_input("") and not dfa.accepts_input("aa")


def test_determinize_dfa_returns_same_automaton(dfa_messy):
    assert dfa_messy.determinize() is dfa_messy


def test_determinize_does_not_modify_original(nfa_ends_with_a):
    nfa_ends_with_a.determinize()
    assert len(nfa_ends_with_a.states) == 2


# --- 37. suppression des ε-transitions ---------------------------------------------------
def test_remove_epsilon_transitions(nfa_epsilon):
    result = nfa_epsilon.remove_epsilon_transitions()
    assert isinstance(result, ExtendedNFA)
    assert all(symbol != "" for _s, _t, symbol in result._edges())
    assert result.accepts_input("a")
    assert not result.accepts_input("") and not result.accepts_input("aa")


def test_remove_epsilon_makes_state_final_when_closure_meets_final(nfa_eps_tail):
    result = nfa_eps_tail.remove_epsilon_transitions()
    assert result.final_states == frozenset({"q1", "q2"})
    assert result.accepts_input("a")
    assert not result.accepts_input("") and not result.accepts_input("aa")


def test_remove_epsilon_without_epsilon_returns_same(nfa_ends_with_a):
    assert nfa_ends_with_a.remove_epsilon_transitions() is nfa_ends_with_a


def test_remove_epsilon_handles_cycle(nfa_eps_cycle):
    result = nfa_eps_cycle.remove_epsilon_transitions()
    assert result.accepts_input("a")
    assert not result.accepts_input("") and not result.accepts_input("aa")


# --- 36. miroir -------------------------------------------------------------------------------
def test_reverse_dfa(dfa_chain):
    mirror = dfa_chain.reverse()                      # L = a b a*  ->  a* b a
    assert isinstance(mirror, ExtendedNFA)
    for word in ("ba", "aba", "aaba"):
        assert mirror.accepts_input(word)
    for word in ("", "b", "ab", "abaa"):
        assert not mirror.accepts_input(word)


def test_double_reverse_gives_back_the_language(dfa_chain):
    twice = dfa_chain.reverse().reverse()
    assert twice.accepts_input("abaa") and twice.accepts_input("ab")
    assert not twice.accepts_input("ba")
    assert "start_1" in twice.states                  # nom de l'état initial toujours frais


def test_reverse_nfa_with_epsilon(nfa_epsilon):
    mirror = nfa_epsilon.reverse()
    assert mirror.accepts_input("a") and not mirror.accepts_input("aa")


def test_reverse_of_empty_language(dfa_empty_language):
    mirror = dfa_empty_language.reverse()
    assert not mirror.accepts_input("") and not mirror.accepts_input("a")


def test_reverse_does_not_modify_original(dfa_chain):
    dfa_chain.reverse()
    assert len(dfa_chain.states) == 3


def test_composition(nfa_ends_with_a):
    """Composabilité : nfa.determinize().reverse().determinize()."""
    result = nfa_ends_with_a.determinize().reverse().determinize()
    # L = mots qui finissent par a  ->  miroir : mots qui commencent par a
    assert result.accepts_input("a") and result.accepts_input("ab")
    assert result.accepts_input("abb")
    assert not result.accepts_input("") and not result.accepts_input("ba")
