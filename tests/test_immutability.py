"""Tests : aucune méthode ne modifie l'automate d'origine (et les automates sont figés)."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def snapshot(a):
    return (a.states, a.input_symbols, repr(a.transitions), a.initial_state, a.final_states)


DFA_CALLS = [
    "trim", "complete", "complement", "minimize", "brzozowski_minimize", "reverse", "determinize",
    "remove_epsilon_transitions", "to_nfa", "to_gnfa", "to_regex", "to_grammar", "residual_automaton",
    "syntactic_monoid", "language_star", "largest_prefix_closed_sublanguage", "dot", "tikz",
    "to_left_grammar", "myhill_nerode_classes", "strongly_connected_components", "useful_states",
    ("run", "aa"), ("animate", "a"), ("left_quotient_by_word", "a"), ("right_quotient_by_word", "a"),
    ("language_union", "self"), ("language_shuffle", "self"), ("language_concatenation", "self"),
    ("language_left_quotient", "self"), ("is_equivalent_check", None),
]


@pytest.mark.parametrize("fixture", ["dfa_messy", "dfa_ends_with_a", "nfa_epsilon", "nfa_ends_with_a", "dfa_cycle"])
@pytest.mark.parametrize("call", [c for c in DFA_CALLS if c != ("is_equivalent_check", None)], ids=str)
def test_methods_do_not_modify_self(request, fixture, call):
    automaton = request.getfixturevalue(fixture)
    before = snapshot(automaton)
    if isinstance(call, tuple):
        name, argument = call
        arguments = (automaton,) if argument == "self" else (argument,)
        if name == "animate":
            arguments = (argument,)
            getattr(automaton, name)(*arguments, engine="builtin")
        else:
            getattr(automaton, name)(*arguments)
    else:
        getattr(automaton, call)()
    assert snapshot(automaton) == before


def test_automata_are_frozen(dfa_chain, nfa_epsilon):
    for automaton in (dfa_chain, nfa_epsilon):
        with pytest.raises(AttributeError):
            automaton.initial_state = "zzz"
        with pytest.raises(AttributeError):
            automaton.states = frozenset()


def test_results_are_new_objects(dfa_ends_with_a):
    assert dfa_ends_with_a.trim() is not dfa_ends_with_a or dfa_ends_with_a.is_trim()
    assert isinstance(dfa_ends_with_a.reverse(), ExtendedNFA)
    assert isinstance(dfa_ends_with_a.minimize(), ExtendedDFA)
