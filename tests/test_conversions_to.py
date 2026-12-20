"""Tests : to_dfa / to_nfa / to_gnfa / to_regex / to_grammar, GNFA étendu, complément d'un NFA."""

import random

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA
from automata_extensions.regex import EMPTY, EPSILON, Regex
from helpers import language_of, random_automaton, random_nfa, words


@pytest.mark.parametrize("seed", range(40))
def test_conversions_preserve_the_language(seed):
    rng = random.Random(seed)
    automaton = random_automaton(rng)
    expected = language_of(automaton)
    assert isinstance(automaton.to_dfa(), ExtendedDFA) and language_of(automaton.to_dfa()) == expected
    assert isinstance(automaton.to_nfa(), ExtendedNFA) and language_of(automaton.to_nfa()) == expected
    gnfa = automaton.to_gnfa()
    assert isinstance(gnfa, ExtendedGNFA)
    assert language_of(gnfa.to_nfa()) == expected
    assert language_of(gnfa.to_dfa()) == expected
    for method in ("elimination", "equations", "gnfa"):
        regex = automaton.to_regex(method)
        assert isinstance(regex, Regex)
        assert frozenset(w for w in words(6) if regex.matches(w)) == expected, method


def test_to_regex_special_languages(dfa_empty_language):
    assert dfa_empty_language.to_regex() == EMPTY
    assert dfa_empty_language.to_regex("gnfa") == EMPTY
    assert dfa_empty_language.to_gnfa().to_regex() == EMPTY
    only_epsilon = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {}}, initial_state="q",
                               final_states={"q"}, allow_partial=True)
    assert only_epsilon.to_regex() == EPSILON and only_epsilon.to_regex("gnfa") == EPSILON


def test_to_regex_unknown_method(dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.to_regex("magic")


def test_dfa_to_dfa_is_identity_and_nfa_to_nfa_too(dfa_chain, nfa_ends_with_a):
    assert dfa_chain.to_dfa() is dfa_chain
    assert nfa_ends_with_a.to_nfa() is nfa_ends_with_a
    assert dfa_chain.to_nfa().is_deterministic()


def test_to_grammar_is_right_grammar(dfa_chain):
    assert str(dfa_chain.to_grammar()) == str(dfa_chain.to_right_grammar())


@pytest.mark.parametrize("seed", range(30))
def test_nfa_complement(seed):
    nfa = random_nfa(random.Random(seed))
    assert language_of(nfa.complement()) == frozenset(words(6)) - language_of(nfa)


# --- ExtendedGNFA -----------------------------------------------------------------------------
@pytest.fixture
def gnfa(nfa_ends_with_a):
    return nfa_ends_with_a.to_gnfa()


def test_gnfa_analyses(gnfa):
    assert gnfa.initial_state in gnfa.accessible_states()
    assert gnfa.final_state in gnfa.useful_states()
    assert not gnfa.is_empty()


def test_gnfa_trim_removes_useless_states():
    nfa = ExtendedNFA(states={"p", "q", "dead", "lost"}, input_symbols={"a"},
                      transitions={"p": {"a": {"q", "dead"}}, "q": {}, "dead": {"a": {"dead"}}, "lost": {"a": {"q"}}},
                      initial_state="p", final_states={"q"})
    gnfa = nfa.to_gnfa()
    trimmed = gnfa.trim()
    assert {"dead", "lost"}.isdisjoint(trimmed.states)
    assert trimmed.initial_state == gnfa.initial_state and trimmed.final_state == gnfa.final_state
    assert trimmed.to_nfa().language_equals(nfa)
    assert gnfa.states == nfa.to_gnfa().states                       # original untouched


def test_gnfa_trim_keeps_final_state_for_empty_language(dfa_empty_language):
    trimmed = dfa_empty_language.to_gnfa().trim()
    assert trimmed.final_state in trimmed.states and trimmed.to_regex() == EMPTY


def test_gnfa_induced_requires_final_state(gnfa):
    with pytest.raises(ValueError):
        gnfa.induced_subautomaton({gnfa.initial_state})


def test_gnfa_unsupported_operations_raise(gnfa):
    for call in (gnfa.complete, gnfa.is_complete, gnfa.is_infinite, gnfa.determinize, gnfa.minimize):
        with pytest.raises(NotImplementedError):
            call()


def test_gnfa_identity_conversion(gnfa):
    assert gnfa.to_gnfa() is gnfa
