"""Tests : nettoyage, forme normale de Chomsky, CYK, dérivations."""

import pytest

from automata_extensions.grammar import Grammar
from helpers import words

GRAMMARS = [
    "S -> a S b | S S | ε",
    "S -> A B | C; A -> a A | a; B -> b | ε; C -> C c",
    "S -> a S | B; B -> b B | ε",
    "S -> A; A -> B | a; B -> C | b; C -> c",
    "E -> E + T | T; T -> T * F | F; F -> ( E ) | x",
    "S -> a S a | b S b | a | b | ε",
]


def language(grammar, length):
    return {w for w in words(length, "".join(sorted(grammar.terminals))) if grammar.derives(w)}


@pytest.mark.parametrize("text", GRAMMARS)
def test_normal_form_preserves_language(text):
    g = Grammar.parse(text)
    cnf = g.to_chomsky_normal_form()
    assert cnf.is_chomsky_normal_form()
    assert language(cnf, 5) == language(g, 5)
    for step in (g.remove_epsilon_rules(), g.remove_unit_rules(), g.remove_useless_symbols()):
        assert language(step, 5) == language(g, 5)


@pytest.mark.parametrize("text", GRAMMARS[:3] + GRAMMARS[5:])
def test_cyk_agrees_with_derives(text):
    g = Grammar.parse(text)
    for w in words(6, "".join(sorted(g.terminals))):
        assert g.cyk(w) == g.derives(w), w


def test_cleaning_properties():
    g = Grammar.parse("S -> A B | a; A -> a; B -> B b; D -> d")
    clean = g.remove_useless_symbols()
    assert clean.variables == {"S"} and clean.rules == (("S", ("a",)),)
    assert Grammar.parse("S -> a S | ε").remove_epsilon_rules().nullable_variables() == {"S'"}
    unit = Grammar.parse("S -> A; A -> B | a; B -> b").remove_unit_rules()
    assert all(not (len(r) == 1 and r[0] in unit.variables) for _, r in unit.rules)


def test_empty_language_grammar():
    g = Grammar.parse("S -> S a")
    assert g.is_empty_language() and g.remove_useless_symbols().rules == ()
    assert not g.cyk("a") and not g.cyk("")


def test_analysis_sets():
    g = Grammar.parse("S -> A B; A -> a | ε; B -> b B")
    assert g.nullable_variables() == {"A"}
    assert g.generating_variables() == {"A"}
    assert g.reachable_symbols() == {"S", "A", "B", "a", "b"}


def test_original_grammar_untouched():
    g = Grammar.parse("S -> a S b | ε")
    rules = g.rules
    g.to_chomsky_normal_form()
    assert g.rules == rules


def test_derivations_of_a_word():
    g = Grammar.parse("S -> a S b | ε")
    left = g.leftmost_derivation("aabb")
    assert left[0] == ("S",) and left[-1] == ("a", "a", "b", "b")
    assert g.rightmost_derivation("aabb")[-1] == ("a", "a", "b", "b")
    assert g.leftmost_derivation("ab" "b") is None and g.rightmost_derivation("ba") is None
    assert g.leftmost_derivation("")[-1] == ()
