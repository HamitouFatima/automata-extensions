"""Tests du lot 6 (partie 1) : élimination des états -> expression régulière."""

import itertools
import re

import pytest

from automata_extensions.fa import ExtendedDFA


def words_up_to(alphabet, length):
    """Tous les mots sur l'alphabet, de longueur 0 à ``length``."""
    for size in range(length + 1):
        for letters in itertools.product(sorted(alphabet), repeat=size):
            yield "".join(letters)


def same_language(automaton, regex, length=6):
    """Compare l'automate et la regex (moteur `re` de Python) sur tous les mots courts."""
    if regex == "∅":
        return not any(automaton.accepts_input(w) for w in words_up_to(automaton.input_symbols, length))
    pattern = regex.replace("ε", "(?:)")
    return all(
        (re.fullmatch(pattern, word) is not None) == automaton.accepts_input(word)
        for word in words_up_to(automaton.input_symbols, length)
    )


# --- résultats exacts sur de petits automates ----------------------------------------
def test_regex_of_star():
    dfa = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}},
                      initial_state="q", final_states={"q"})
    assert dfa.to_regex_by_elimination() == "a*"


def test_regex_of_single_letter():
    dfa = ExtendedDFA(states={"p", "q"}, input_symbols={"a"},
                      transitions={"p": {"a": "q"}, "q": {}},
                      initial_state="p", final_states={"q"}, allow_partial=True)
    assert dfa.to_regex_by_elimination() == "a"


def test_parallel_edges_become_a_union():
    dfa = ExtendedDFA(states={"p", "q"}, input_symbols={"a", "b"},
                      transitions={"p": {"a": "q", "b": "q"}, "q": {}},
                      initial_state="p", final_states={"q"}, allow_partial=True)
    assert dfa.to_regex_by_elimination() == "a|b"


def test_regex_of_chain(dfa_chain):
    assert dfa_chain.to_regex_by_elimination() == "aba*"


def test_empty_language_gives_empty_set(dfa_empty_language, dfa_unreachable_final):
    assert dfa_empty_language.to_regex_by_elimination() == "∅"
    assert dfa_unreachable_final.to_regex_by_elimination() == "∅"


def test_empty_word_only():
    dfa = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {}},
                      initial_state="q", final_states={"q"}, allow_partial=True)
    assert dfa.to_regex_by_elimination() == "ε"


# --- le langage est correct, quel que soit l'automate ou l'ordre ---------------------------
@pytest.mark.parametrize("name", [
    "dfa_chain", "dfa_messy", "dfa_cycle", "dfa_finite", "dfa_parity", "dfa_all",
    "dfa_ends_with_a", "dfa_prefix_closed", "dfa_not_prefix_closed",
    "nfa_epsilon", "nfa_eps_cycle", "nfa_eps_tail", "nfa_ends_with_a",
])
def test_regex_recognises_the_same_language(name, request):
    automaton = request.getfixturevalue(name)
    assert same_language(automaton, automaton.to_regex_by_elimination())


def test_order_changes_the_regex_not_the_language(dfa_messy):
    default = dfa_messy.to_regex_by_elimination()
    reverse_order = dfa_messy.to_regex_by_elimination(order=sorted(dfa_messy.states, reverse=True))
    assert same_language(dfa_messy, default) and same_language(dfa_messy, reverse_order)


def test_regex_after_minimisation(dfa_parity):
    regex = dfa_parity.minimize().to_regex_by_elimination()
    assert same_language(dfa_parity, regex, length=8)


def test_regex_of_nfa_with_epsilon_edges(nfa_eps_cycle):
    assert same_language(nfa_eps_cycle, nfa_eps_cycle.to_regex_by_elimination())


# --- étapes d'élimination -------------------------------------------------------------------------
def test_elimination_steps(dfa_chain):
    steps = dfa_chain.state_elimination_steps()
    assert [state for state, _ in steps] == ["q0", "q1", "q2"]
    last_labels = dict(steps[-1][1])
    assert list(last_labels) == [("start", "end")]          # il ne reste qu'une arête
    assert last_labels[("start", "end")] == "aba*"


def test_elimination_steps_mention_no_eliminated_state(dfa_chain):
    for position, (state, labels) in enumerate(dfa_chain.state_elimination_steps()):
        removed = {s for s, _ in dfa_chain.state_elimination_steps()[: position + 1]}
        assert all(p not in removed and q not in removed for (p, q), _ in labels)


# --- erreurs -------------------------------------------------------------------------------------------
def test_invalid_order(dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.to_regex_by_elimination(order=["q0", "q1"])
    with pytest.raises(ValueError):
        dfa_chain.to_regex_by_elimination(order=["q0", "q1", "zzz"])


def test_symbol_that_is_not_a_single_character():
    dfa = ExtendedDFA(states={"q"}, input_symbols={"ab"}, transitions={"q": {"ab": "q"}},
                      initial_state="q", final_states={"q"})
    with pytest.raises(ValueError):
        dfa.to_regex_by_elimination()


def test_regex_operator_used_as_symbol():
    dfa = ExtendedDFA(states={"q"}, input_symbols={"*"}, transitions={"q": {"*": "q"}},
                      initial_state="q", final_states={"q"})
    with pytest.raises(ValueError):
        dfa.to_regex_by_elimination()


def test_elimination_does_not_modify_the_automaton(dfa_messy):
    dfa_messy.to_regex_by_elimination()
    assert len(dfa_messy.states) == 5
