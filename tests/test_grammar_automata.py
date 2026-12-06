"""Tests du lot 9 (partie 2) : conversions automate <-> grammaire régulière (point 55)."""

import itertools

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.grammar import Grammar

AUTOMATA = [
    "dfa_chain", "dfa_messy", "dfa_cycle", "dfa_finite", "dfa_parity", "dfa_all",
    "dfa_ends_with_a", "dfa_prefix_closed", "dfa_not_prefix_closed", "dfa_empty_language",
    "nfa_epsilon", "nfa_eps_cycle", "nfa_eps_tail", "nfa_ends_with_a",
]


def words(alphabet, length):
    for size in range(length + 1):
        for letters in itertools.product(sorted(alphabet), repeat=size):
            yield "".join(letters)


# --- automate -> grammaire --------------------------------------------------------------------------
def test_right_grammar_of_a_small_dfa(dfa_chain):
    grammar = dfa_chain.to_right_grammar()
    assert str(grammar) == "q0 -> a q1\nq1 -> b q2\nq2 -> a q2 | ε"
    assert grammar.start == "q0" and grammar.is_right_linear()


def test_epsilon_edges_give_unit_rules(nfa_epsilon):
    grammar = nfa_epsilon.to_right_grammar()
    assert ("q0", ("q1",)) in grammar.rules               # q0 --ε--> q1
    assert ("q2", ()) in grammar.rules                    # q2 est final


def test_dead_state_has_no_rule(dfa_messy):
    grammar = dfa_messy.to_right_grammar()
    assert "q4" in grammar.variables
    assert grammar.productions["q4"] == (("a", "q4"),)    # boucle sans issue, ne dérive aucun mot


@pytest.mark.parametrize("name", AUTOMATA)
def test_right_grammar_generates_the_language(name, request):
    automaton = request.getfixturevalue(name)
    grammar = automaton.to_right_grammar()
    for word in words(automaton.input_symbols, 5):
        assert grammar.derives(word) == automaton.accepts_input(word), word


@pytest.mark.parametrize("name", AUTOMATA)
def test_left_grammar_generates_the_language(name, request):
    automaton = request.getfixturevalue(name)
    grammar = automaton.to_left_grammar()
    assert grammar.is_left_linear()
    for word in words(automaton.input_symbols, 5):
        assert grammar.derives(word) == automaton.accepts_input(word), word


def test_variable_names_avoid_clashes_with_terminals():
    dfa = ExtendedDFA(states={"a", "b"}, input_symbols={"a", "b"},
                      transitions={"a": {"a": "b", "b": "a"}, "b": {"a": "b", "b": "a"}},
                      initial_state="a", final_states={"b"})
    grammar = dfa.to_right_grammar()
    assert not grammar.variables & grammar.terminals
    for word in words("ab", 4):
        assert grammar.derives(word) == dfa.accepts_input(word)


def test_set_valued_states_become_readable_variables(nfa_ends_with_a):
    grammar = nfa_ends_with_a.determinize().to_right_grammar()
    assert "{p,q}" in grammar.variables and "{p}" in grammar.variables


# --- grammaire -> automate -----------------------------------------------------------------------------
def test_nfa_of_a_right_linear_grammar():
    nfa = Grammar.parse("S -> a S | b A\nA -> b A | ε").to_nfa()
    assert isinstance(nfa, ExtendedNFA)
    assert nfa.accepts_input("aabbb") and nfa.accepts_input("b")
    assert not nfa.accepts_input("") and not nfa.accepts_input("aa") and not nfa.accepts_input("ba")


def test_rule_a_to_terminal_goes_to_a_shared_final_state():
    nfa = Grammar.parse("S -> a | b").to_nfa()
    assert len(nfa.states) == 2                           # S et un seul état final F
    assert nfa.accepts_input("a") and nfa.accepts_input("b") and not nfa.accepts_input("ab")


def test_long_terminal_prefix_uses_intermediate_states():
    nfa = Grammar.parse("S -> a b c S | ε").to_nfa()
    assert nfa.accepts_input("") and nfa.accepts_input("abc") and nfa.accepts_input("abcabc")
    assert not nfa.accepts_input("ab") and not nfa.accepts_input("abca")


def test_unit_rule_becomes_an_epsilon_transition():
    nfa = Grammar.parse("S -> A | b\nA -> a A | a").to_nfa()
    assert nfa.accepts_input("aaa") and nfa.accepts_input("b") and not nfa.accepts_input("")
    assert any(symbol == "" for _s, _t, symbol in nfa._edges())


def test_left_linear_grammar_is_converted_through_its_mirror():
    grammar = Grammar.parse("S -> S a | S b | a b")        # mots qui commencent par ab
    assert grammar.is_left_linear() and not grammar.is_right_linear()
    nfa = grammar.to_nfa()
    for word in words("ab", 6):
        assert nfa.accepts_input(word) == (word.startswith("ab")), word


def test_to_nfa_with_a_larger_alphabet():
    nfa = Grammar.parse("S -> a S | ε").to_nfa({"a", "b"})
    assert nfa.input_symbols == frozenset({"a", "b"})
    assert nfa.accepts_input("aaa") and not nfa.accepts_input("b")


def test_to_nfa_errors():
    with pytest.raises(ValueError):
        Grammar.parse("S -> a S b | ε").to_nfa()           # pas régulière
    with pytest.raises(ValueError):
        Grammar.parse("S -> ε").to_nfa()                   # aucun terminal, pas d'alphabet
    with pytest.raises(ValueError):
        Grammar.parse("S -> a S | ε").to_nfa({"b"})        # alphabet qui oublie 'a'


def test_nfa_agrees_with_the_grammar_on_all_short_words():
    for text in ("S -> a S | b A\nA -> b A | ε", "S -> a b S | c", "S -> S a | b", "S -> a A | ε\nA -> S | b"):
        grammar = Grammar.parse(text)
        nfa = grammar.to_nfa()
        for word in words(sorted(grammar.terminals), 6):
            assert nfa.accepts_input(word) == grammar.derives(word), (text, word)


# --- aller-retour ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", AUTOMATA)
def test_round_trip_automaton_grammar_automaton(name, request):
    """automate -> grammaire droite -> NFA : même langage que l'automate de départ."""
    automaton = request.getfixturevalue(name)
    rebuilt = automaton.to_right_grammar().to_nfa(automaton.input_symbols)
    assert rebuilt.language_equals(automaton)


@pytest.mark.parametrize("name", AUTOMATA)
def test_round_trip_through_a_left_grammar(name, request):
    automaton = request.getfixturevalue(name)
    rebuilt = automaton.to_left_grammar().to_nfa(automaton.input_symbols)
    assert rebuilt.language_equals(automaton)


def test_grammar_to_automaton_to_grammar_keeps_the_language():
    grammar = Grammar.parse("S -> a S | b A\nA -> b A | c")
    back = grammar.to_nfa().minimize().to_right_grammar()
    for word in words("abc", 5):
        assert back.derives(word) == grammar.derives(word), word


def test_conversions_do_not_modify_the_automaton(dfa_messy):
    dfa_messy.to_right_grammar()
    dfa_messy.to_left_grammar()
    assert len(dfa_messy.states) == 5


def test_printing_puts_the_start_symbol_first(nfa_epsilon):
    grammar = nfa_epsilon.to_left_grammar()                    # l'axiome est « start », créé en dernier
    assert str(grammar).splitlines()[0].startswith(f"{grammar.start} ->")


@pytest.mark.parametrize("name", ["dfa_chain", "dfa_ends_with_a", "nfa_epsilon", "nfa_ends_with_a"])
def test_printed_grammars_can_be_read_back(name, request):
    """grammaire -> texte -> grammaire : même axiome et même langage."""
    automaton = request.getfixturevalue(name)
    for grammar in (automaton.to_right_grammar(), automaton.to_left_grammar()):
        again = Grammar.from_rules(Grammar.parse(str(grammar)).rules, start=Grammar.parse(str(grammar)).start,
                                   terminals=grammar.terminals)
        assert again.start == grammar.start
        for word in words(automaton.input_symbols, 4):
            assert again.derives(word) == automaton.accepts_input(word)
