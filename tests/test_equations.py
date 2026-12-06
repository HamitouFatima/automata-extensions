"""Tests du lot 8 (partie 2) : lemme d'Arden, systèmes d'équations, DFA -> regex."""

import itertools
import re

import pytest

from automata_extensions.fa import ExtendedDFA
from automata_extensions.regex import EMPTY, EPSILON, arden, parse, solve_system

AUTOMATA = [
    "dfa_chain", "dfa_messy", "dfa_cycle", "dfa_finite", "dfa_parity", "dfa_all",
    "dfa_ends_with_a", "dfa_prefix_closed", "dfa_not_prefix_closed",
    "nfa_epsilon", "nfa_eps_cycle", "nfa_eps_tail", "nfa_ends_with_a",
]


def words(alphabet, length):
    for size in range(length + 1):
        for letters in itertools.product(sorted(alphabet), repeat=size):
            yield "".join(letters)


# --- 57. lemme d'Arden ------------------------------------------------------------------------------
def test_arden_basic():
    assert str(arden(parse("a"), parse("b"))) == "a*b"
    assert str(arden(parse("a|b"), parse("c"))) == "(a|b)*c"


def test_arden_with_neutral_cases():
    assert arden(EMPTY, parse("b")) == parse("b")        # X = ∅ X | B  donne  X = B
    assert arden(EPSILON, parse("b")) == parse("b")      # ε* = ε
    assert arden(parse("a"), EMPTY) == EMPTY             # X = A X  donne  X = ∅ (plus petite solution)


@pytest.mark.parametrize("a, b", [("a", "b"), ("a|b", "c"), ("ab", "a|c"), ("a*", "b"), ("ε|a", "b")])
def test_arden_solution_satisfies_the_equation(a, b):
    """X = A* B vérifie bien X = A X | B."""
    left_a, right_b = parse(a), parse(b)
    solution = arden(left_a, right_b)
    from automata_extensions.regex import concat, union
    assert solution.equivalent(union(concat(left_a, solution), right_b))


# --- 58. systèmes d'équations -------------------------------------------------------------------------
def test_solve_a_small_system():
    # X0 = a X1 ;  X1 = b X0 | ε   donne   X0 = (ab)* a
    a, b = parse("a"), parse("b")
    solution = solve_system([[EMPTY, a], [b, EMPTY]], [EMPTY, EPSILON])
    assert solution[0].equivalent(parse("(ab)*a"))
    assert solution[1].equivalent(parse("(ba)*"))


def test_solve_system_does_not_modify_its_input():
    a = parse("a")
    matrix = [[a]]
    solve_system(matrix, [EPSILON])
    assert matrix == [[a]]


def test_solve_system_needs_a_square_matrix():
    with pytest.raises(ValueError):
        solve_system([[EMPTY, EMPTY]], [EMPTY])


def test_equation_system_as_text(dfa_chain):
    assert dfa_chain.equation_system() == ("X_q0 = a X_q1", "X_q1 = b X_q2", "X_q2 = a X_q2 | ε")


def test_equation_system_parallel_edges_and_dead_state():
    dfa = ExtendedDFA(states={"p", "q"}, input_symbols={"a", "b"},
                      transitions={"p": {"a": "q", "b": "q"}, "q": {}},
                      initial_state="p", final_states={"q"}, allow_partial=True)
    assert dfa.equation_system() == ("X_p = (a|b) X_q", "X_q = ε")


def test_equation_system_shows_empty_right_hand_side(dfa_empty_language):
    assert dfa_empty_language.equation_system() == ("X_q0 = a X_q0",)


# --- 54. DFA -> regex par équations --------------------------------------------------------------------
def test_regex_by_equations_exact_results(dfa_chain, dfa_all, dfa_empty_language):
    assert dfa_chain.to_regex_by_equations() == "aba*"
    assert dfa_all.to_regex_by_equations() == "(a|b)*"
    assert dfa_empty_language.to_regex_by_equations() == "∅"


@pytest.mark.parametrize("name", AUTOMATA)
def test_regex_by_equations_recognises_the_same_language(name, request):
    automaton = request.getfixturevalue(name)
    regex = parse(automaton.to_regex_by_equations())
    for word in words(automaton.input_symbols, 6):
        assert regex.matches(word) == automaton.accepts_input(word), word


@pytest.mark.parametrize("name", AUTOMATA)
def test_elimination_and_equations_agree(name, request):
    """Deux méthodes très différentes (lot 6 et lot 8) donnent des regex équivalentes."""
    automaton = request.getfixturevalue(name)
    by_elimination = parse(automaton.to_regex_by_elimination())
    by_equations = parse(automaton.to_regex_by_equations())
    assert by_elimination.equivalent(by_equations)


@pytest.mark.parametrize("name", AUTOMATA)
def test_round_trip_automaton_regex_automaton(name, request):
    """automate -> regex -> NFA de Thompson -> même langage que l'automate de départ."""
    automaton = request.getfixturevalue(name)
    regex = parse(automaton.to_regex_by_equations())
    rebuilt = regex.to_nfa(automaton.input_symbols)
    assert rebuilt.language_equals(automaton)


def test_round_trip_through_derivatives(dfa_parity):
    regex = parse(dfa_parity.to_regex_by_equations())
    assert regex.to_dfa(dfa_parity.input_symbols).minimize().is_isomorphic(dfa_parity.minimize())


def test_order_changes_the_regex_not_the_language(dfa_messy):
    default = parse(dfa_messy.to_regex_by_equations())
    reverse = parse(dfa_messy.to_regex_by_equations(order=sorted(dfa_messy.states, reverse=True)))
    assert default.equivalent(reverse)


def test_invalid_order(dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.to_regex_by_equations(order=["q0"])


def test_symbol_that_clashes_with_the_regex_syntax():
    dfa = ExtendedDFA(states={"q"}, input_symbols={"+"}, transitions={"q": {"+": "q"}},
                      initial_state="q", final_states={"q"})
    with pytest.raises(ValueError):
        dfa.to_regex_by_equations()
    with pytest.raises(ValueError):
        dfa.to_regex_by_elimination()


def test_equations_do_not_modify_the_automaton(dfa_messy):
    dfa_messy.to_regex_by_equations()
    assert len(dfa_messy.states) == 5
