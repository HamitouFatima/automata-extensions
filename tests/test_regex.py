"""Tests du lot 8 (partie 1) : arbre syntaxique, analyseur, dérivées, Thompson, DFA des dérivées."""

import dataclasses
import itertools
import re

import pytest

from automata_extensions.regex import (
    EMPTY, EPSILON, Concat, Regex, Star, Symbol, Union, concat, parse, star, union,
)

TEXTS = [
    "a", "ab", "a|b", "a*", "(a|b)*", "(a|b)*abb", "a(b|c)*d", "(ab)*|c", "a+b?",
    "(a*b*)*", "ε", "a|ε", "(a|ε)b", "((a|b)(a|b))*", "a*b*a*", "(aa|b)*(a|ε)",
]


def words(alphabet, length):
    for size in range(length + 1):
        for letters in itertools.product(sorted(alphabet), repeat=size):
            yield "".join(letters)


def python_pattern(text):
    """Traduit notre syntaxe vers le moteur `re` de Python (ε et ∅ n'y existent pas)."""
    return text.replace("ε", "(?:)").replace("∅", "(?!)")


# --- affichage et analyseur --------------------------------------------------------------------
@pytest.mark.parametrize("text", TEXTS)
def test_print_then_parse_gives_the_same_expression(text):
    regex = parse(text)
    assert parse(str(regex)) == regex


@pytest.mark.parametrize("text", ["a", "ab", "a|b", "a*", "(a|b)*abb", "a(b|c)*d", "ε", "∅", "(ab)*|c"])
def test_canonical_texts_are_printed_unchanged(text):
    assert str(parse(text)) == text


def test_normal_form():
    assert parse("b|a") == parse("a|b")                  # commutativité
    assert parse("a|a") == parse("a")                    # idempotence
    assert parse("a|(b|c)") == parse("(a|b)|c")          # associativité
    assert parse("aε") == parse("a") == parse("εa")      # ε neutre
    assert parse("a∅") == EMPTY and parse("∅a") == EMPTY # ∅ absorbant
    assert parse("a|∅") == parse("a")                    # ∅ neutre pour l'union
    assert parse("(a*)*") == parse("a*")
    assert parse("ε|a*") == parse("a*")
    assert parse("(ε|a)*") == parse("a*")
    assert parse("∅*") == EPSILON and parse("ε*") == EPSILON


def test_plus_and_optional_are_sugar():
    assert parse("a+") == parse("aa*")
    assert parse("a?").matches("") and parse("a?").matches("a") and not parse("a?").matches("aa")


def test_spaces_are_ignored():
    assert parse(" a | b * ") == parse("a|b*")


@pytest.mark.parametrize("text", ["", "(", "a)", "|a", "a|", "a||b", "*a", "()", "(a", "a(b"])
def test_syntax_errors(text):
    with pytest.raises(ValueError):
        parse(text)


def test_reserved_characters_are_not_symbols():
    for char in "|*+?()ε∅ ":
        with pytest.raises(ValueError):
            Symbol(char)
    with pytest.raises(ValueError):
        Symbol("ab")


def test_nodes_are_immutable_and_hashable():
    regex = parse("a|b")
    with pytest.raises(dataclasses.FrozenInstanceError):
        regex.parts = ()
    assert len({parse("a|b"), parse("b|a"), parse("ab")}) == 2


def test_simplify_rebuilds_the_canonical_form():
    messy = Union((Symbol("a"), Symbol("a")))            # construit « à la main », non normalisé
    assert messy.simplify() == Symbol("a")
    assert Star(Star(Symbol("a"))).simplify() == star(Symbol("a"))
    assert Concat((Symbol("a"), EPSILON)).simplify() == Symbol("a")


def test_alphabet_and_nullable():
    assert parse("(a|b)*c").alphabet() == frozenset("abc")
    assert EMPTY.alphabet() == frozenset()
    assert parse("a*").nullable() and parse("a|ε").nullable() and parse("a*b*").nullable()
    assert not parse("ab").nullable() and not parse("a|b").nullable() and not EMPTY.nullable()


# --- 49. dérivées de Brzozowski --------------------------------------------------------------------
def test_derivative_rules():
    a = Symbol("a")
    assert EMPTY.derivative("a") == EMPTY and EPSILON.derivative("a") == EMPTY
    assert a.derivative("a") == EPSILON and a.derivative("b") == EMPTY
    assert parse("ab").derivative("a") == parse("b")
    assert parse("a|b").derivative("a") == EPSILON
    assert parse("a*").derivative("a") == parse("a*")
    assert parse("a*b").derivative("b") == EPSILON
    assert parse("ab").derivative("b") == EMPTY


def test_derivative_of_concatenation_with_nullable_first_part():
    assert parse("a*b").derivative("a") == parse("a*b")          # D(a*) b
    assert parse("(a|ε)b").derivative("b") == EPSILON            # le premier facteur est nullable


def test_derivative_example_from_the_course():
    assert str(parse("(a|b)*abb").derivative("a")) == "(a|b)*abb|bb"
    assert str(parse("(a|b)*abb").derivative("b")) == "(a|b)*abb"


def test_derivative_by_word():
    assert parse("abc").derivative_by_word("ab") == parse("c")
    assert parse("abc").derivative_by_word("") == parse("abc")
    assert parse("abc").derivative_by_word("b") == EMPTY


@pytest.mark.parametrize("text", TEXTS)
def test_matches_agrees_with_python_re(text):
    regex = parse(text)
    pattern = python_pattern(text)
    for word in words(regex.alphabet() or {"a"}, 6):
        assert regex.matches(word) == (re.fullmatch(pattern, word) is not None), (text, word)


def test_matches_with_empty_language():
    assert not EMPTY.matches("") and not EMPTY.matches("a")


# --- 51. construction de Thompson ----------------------------------------------------------------------
@pytest.mark.parametrize("text", TEXTS)
def test_thompson_nfa_recognises_the_same_language(text):
    regex = parse(text)
    nfa = regex.to_nfa(regex.alphabet() or {"a"})
    for word in words(regex.alphabet() or {"a"}, 6):
        assert nfa.accepts_input(word) == regex.matches(word), (text, word)


@pytest.mark.parametrize("text", ["a", "ab", "a|b", "a*", "(a|b)*abb", "ε", "∅"])
def test_thompson_structure(text):
    nfa = parse(text).to_nfa({"a", "b"})
    (final,) = nfa.final_states                                  # un seul état final
    edges = nfa._edges()
    assert all(source != final for source, _t, _s in edges)      # sans arête sortante
    assert all(target != nfa.initial_state for _s, target, _l in edges)   # initial sans arête entrante


def test_thompson_state_count_is_linear():
    nfa = parse("(a|b)*abb").to_nfa()
    assert len(nfa.states) <= 4 * 8                              # quelques états par opérateur / symbole


def test_thompson_for_expressions_without_symbols_needs_an_alphabet():
    with pytest.raises(ValueError):
        EPSILON.to_nfa()
    with pytest.raises(ValueError):
        EMPTY.to_nfa()
    assert EPSILON.to_nfa({"a"}).accepts_input("")
    assert not EMPTY.to_nfa({"a"}).accepts_input("")


def test_thompson_rejects_an_alphabet_that_misses_symbols():
    with pytest.raises(ValueError):
        parse("ab").to_nfa({"a"})


def test_thompson_accepts_a_larger_alphabet():
    nfa = parse("a").to_nfa({"a", "b"})
    assert nfa.accepts_input("a") and not nfa.accepts_input("b")


# --- DFA direct par les dérivées --------------------------------------------------------------------------
@pytest.mark.parametrize("text", TEXTS)
def test_derivative_dfa_recognises_the_same_language(text):
    regex = parse(text)
    dfa = regex.to_dfa(regex.alphabet() or {"a"})
    assert dfa.is_complete() and dfa.is_deterministic()
    for word in words(regex.alphabet() or {"a"}, 6):
        assert dfa.accepts_input(word) == regex.matches(word), (text, word)


def test_derivative_dfa_states_are_derivatives():
    dfa = parse("(a|b)*abb").to_dfa()
    assert parse("(a|b)*abb") in dfa.states
    assert parse("(a|b)*abb|bb") in dfa.states
    assert len(dfa.states) == 4 and dfa.is_minimal()


@pytest.mark.parametrize("text", TEXTS)
def test_two_constructions_give_the_same_minimal_dfa(text):
    """Thompson + sous-ensembles + minimisation = dérivées + minimisation (unicité du minimal)."""
    regex = parse(text)
    alphabet = regex.alphabet() or {"a"}
    by_derivatives = regex.to_dfa(alphabet).minimize()
    by_thompson = regex.to_nfa(alphabet).determinize().minimize()
    assert by_derivatives.is_isomorphic(by_thompson)


def test_equivalent_expressions():
    assert parse("(a|b)*").equivalent(parse("(a*b*)*"))
    assert parse("a(b|c)").equivalent(parse("ab|ac"))
    assert not parse("ab").equivalent(parse("ba"))
    assert EMPTY.equivalent(parse("a∅"))


def test_epsilon_is_not_equivalent_to_a_star():
    assert not EPSILON.equivalent(parse("a*"))
    assert parse("a*").equivalent(parse("ε|aa*"))


def test_regex_is_usable_as_a_state_label(dfa_chain):
    dfa = parse("ab*").to_dfa()
    assert "ab*" in dfa.dot()                                    # les états sont affichés comme des regex
