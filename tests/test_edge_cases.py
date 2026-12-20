"""Tests : cas limites (un seul état, langage vide, puits, alphabets différents, mot vide)."""

import pytest

from automata_extensions.fa import ExtendedDFA
from helpers import language_of

ALL_CALLS = ["trim", "complete", "complement", "minimize", "brzozowski_minimize", "reverse",
             "determinize", "to_regex", "residual_automaton", "language_star", "dot", "tikz"]


@pytest.fixture
def one_state_final():
    return ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}},
                       initial_state="q", final_states={"q"})


@pytest.fixture
def one_state_nothing():
    return ExtendedDFA(states={"q"}, input_symbols={"a", "b"}, transitions={"q": {}},
                       initial_state="q", final_states=set(), allow_partial=True)


@pytest.mark.parametrize("fixture", ["one_state_final", "one_state_nothing", "dfa_empty_language",
                                     "dfa_unreachable_final", "nfa_eps_cycle"])
@pytest.mark.parametrize("call", ALL_CALLS)
def test_algorithms_never_crash_on_degenerate_automata(request, fixture, call):
    getattr(request.getfixturevalue(fixture), call)()


def test_single_state_automata(one_state_final, one_state_nothing):
    assert one_state_final.is_universal() and one_state_final.is_infinite() and one_state_final.is_minimal()
    assert one_state_nothing.is_empty() and not one_state_nothing.is_infinite()
    assert one_state_nothing.complete().states == {"q", "sink"}
    assert one_state_nothing.complement().is_universal()
    assert one_state_nothing.minimize().states and one_state_nothing.minimize().is_minimal()


def test_empty_language_everywhere(dfa_empty_language):
    assert dfa_empty_language.is_empty() and dfa_empty_language.is_finite()
    assert dfa_empty_language.shortest_word() is None
    assert dfa_empty_language.trim().states == {"q0"}
    assert dfa_empty_language.language_shuffle(dfa_empty_language).is_empty()
    assert dfa_empty_language.language_star().accepts_input("")
    assert dfa_empty_language.complement().is_universal()
    assert dfa_empty_language.syntactic_monoid() is not None


def test_sink_and_unreachable_states(dfa_messy):
    assert dfa_messy.accessible_states() == {"q0", "q1", "q2", "q4"}
    assert dfa_messy.trim().states == {"q0", "q1", "q2"}
    assert dfa_messy.minimize().language_equals(dfa_messy)


def test_epsilon_cycle(nfa_eps_cycle):
    assert nfa_eps_cycle.is_finite() and nfa_eps_cycle.has_cycle()
    assert language_of(nfa_eps_cycle.remove_epsilon_transitions()) == {"a"}
    assert nfa_eps_cycle.epsilon_closure("q0") == {"q0", "q1"}


def test_empty_word_handling(dfa_ends_with_a):
    assert not dfa_ends_with_a.accepts("")
    assert dfa_ends_with_a.complement().accepts("")
    assert dfa_ends_with_a.left_quotient_by_word("").language_equals(dfa_ends_with_a)


def test_different_alphabets_are_rejected(dfa_ends_with_a):
    other = ExtendedDFA(states={"p"}, input_symbols={"a"}, transitions={"p": {"a": "p"}},
                        initial_state="p", final_states={"p"})
    for call in (dfa_ends_with_a.language_union, dfa_ends_with_a.language_intersection,
                 dfa_ends_with_a.language_difference, dfa_ends_with_a.language_concatenation,
                 dfa_ends_with_a.language_shuffle, dfa_ends_with_a.language_equals,
                 dfa_ends_with_a.language_subset, dfa_ends_with_a.language_disjoint):
        with pytest.raises(ValueError):
            call(other)
    assert not dfa_ends_with_a.is_isomorphic(other)


def test_parameter_errors(dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.induced_subautomaton({"zzz"})
    with pytest.raises(ValueError):
        dfa_chain.induced_subautomaton({"q1"})            # initial state missing
    with pytest.raises(ValueError):
        dfa_chain.is_accessible("zzz")
    with pytest.raises(ValueError):
        dfa_chain.left_quotient_by_word("c")
    with pytest.raises(ValueError):
        dfa_chain.quotient_by([{"q0"}])                   # not a partition
    with pytest.raises(ValueError):
        dfa_chain.save("x.unknown")
    with pytest.raises(TypeError):
        dfa_chain.language_union(42)
