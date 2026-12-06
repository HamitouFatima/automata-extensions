"""Tests du lot 4 : produit, inclusion, égalité, isomorphisme, langage universel."""

import pytest
from automata.fa.dfa import DFA

from automata_extensions.fa import ExtendedDFA, ExtendedNFA

# Langages utilisés (alphabet {a, b}) :
#   dfa_chain    : a b a*        dfa_messy : a a a*   (aa, aaa, ...)
#   dfa_all      : tous les mots  dfa_ends_with_a : mots finissant par a


# --- mot le plus court ----------------------------------------------------------
def test_shortest_word(dfa_chain, dfa_messy, dfa_empty_language):
    assert dfa_chain.shortest_word() == "ab"
    assert dfa_messy.shortest_word() == "aa"
    assert dfa_empty_language.shortest_word() is None


def test_shortest_word_empty_word(dfa_all):
    assert dfa_all.shortest_word() == ""          # le mot vide n'est pas None


def test_shortest_word_with_epsilon(nfa_epsilon, nfa_eps_tail):
    assert nfa_epsilon.shortest_word() == "a"
    assert nfa_eps_tail.shortest_word() == "a"


# --- 23. produit cartésien paresseux ---------------------------------------------------
def test_product_intersection_is_lazy(dfa_chain, dfa_renamed_chain):
    product = dfa_chain.product(dfa_renamed_chain, lambda a, b: a and b)
    assert isinstance(product, ExtendedDFA)
    assert len(product.states) == 4               # et non 4 x 4 = 16 couples
    assert product.final_states == frozenset({("q2", "z")})
    assert product.accepts_input("ab") and product.accepts_input("aba")
    assert not product.accepts_input("a") and not product.accepts_input("")


def test_product_union(dfa_chain, dfa_messy):
    union = dfa_chain.product(dfa_messy, lambda a, b: a or b)
    for word in ("ab", "aba", "aa", "aaa"):
        assert union.accepts_input(word)
    for word in ("", "a", "b", "ba"):
        assert not union.accepts_input(word)


def test_product_works_on_nfa(nfa_ends_with_a, dfa_ends_with_a):
    product = nfa_ends_with_a.product(dfa_ends_with_a, lambda a, b: a and b)
    assert product.accepts_input("ba") and not product.accepts_input("ab")


def test_product_rejects_different_alphabets(dfa_chain, dfa_empty_language):
    with pytest.raises(ValueError):
        dfa_chain.product(dfa_empty_language, lambda a, b: a and b)


def test_product_rejects_plain_automata_lib_object(dfa_chain):
    plain = DFA(
        states={"s"},
        input_symbols={"a", "b"},
        transitions={"s": {"a": "s", "b": "s"}},
        initial_state="s",
        final_states={"s"},
    )
    with pytest.raises(TypeError):
        dfa_chain.product(plain, lambda a, b: a and b)


def test_product_does_not_modify_operands(dfa_chain, dfa_messy):
    dfa_chain.product(dfa_messy, lambda a, b: a or b)
    assert len(dfa_chain.states) == 3 and len(dfa_messy.states) == 5


# --- 24. inclusion -------------------------------------------------------------------------
def test_language_subset(dfa_chain, dfa_messy, dfa_all):
    assert dfa_chain.language_subset(dfa_all)
    assert dfa_messy.language_subset(dfa_all)
    assert not dfa_all.language_subset(dfa_chain)
    assert not dfa_chain.language_subset(dfa_messy)


def test_inclusion_counterexample(dfa_all, dfa_chain):
    assert dfa_all.inclusion_counterexample(dfa_chain) == ""   # le mot vide
    assert dfa_chain.inclusion_counterexample(dfa_all) is None


def test_subset_with_nfa(nfa_ends_with_a, dfa_ends_with_a, dfa_all):
    assert nfa_ends_with_a.language_subset(dfa_all)
    assert dfa_all.language_subset(nfa_ends_with_a) is False
    assert nfa_ends_with_a.language_subset(dfa_ends_with_a)


def test_language_disjoint(dfa_chain, dfa_messy, dfa_renamed_chain):
    assert dfa_chain.language_disjoint(dfa_messy)        # ab... contre aa...
    assert not dfa_chain.language_disjoint(dfa_renamed_chain)


# --- 25. égalité de langages -----------------------------------------------------------------
def test_language_equals_nfa_and_dfa(nfa_ends_with_a, dfa_ends_with_a):
    assert nfa_ends_with_a.language_equals(dfa_ends_with_a)
    assert dfa_ends_with_a.language_equals(nfa_ends_with_a)


def test_language_equals_different_structure_same_language(dfa_chain, dfa_renamed_chain):
    assert dfa_chain.language_equals(dfa_renamed_chain)


def test_language_not_equal(dfa_chain, dfa_messy):
    assert not dfa_chain.language_equals(dfa_messy)


def test_distinguishing_word(dfa_chain, dfa_messy):
    word = dfa_chain.distinguishing_word(dfa_messy)
    assert word in {"aa", "ab"}                          # les mots les plus courts qui diffèrent
    assert dfa_chain.accepts_input(word) != dfa_messy.accepts_input(word)


def test_distinguishing_word_none_when_equal(nfa_ends_with_a, dfa_ends_with_a):
    assert nfa_ends_with_a.distinguishing_word(dfa_ends_with_a) is None


# --- 26. isomorphisme ----------------------------------------------------------------------------
def test_isomorphic_after_renaming(dfa_chain, dfa_renamed_chain):
    assert dfa_chain.is_isomorphic(dfa_renamed_chain)
    assert dfa_renamed_chain.is_isomorphic(dfa_chain)


def test_not_isomorphic_when_finals_differ(dfa_chain, dfa_chain_other_final):
    assert not dfa_chain.is_isomorphic(dfa_chain_other_final)


def test_not_isomorphic_when_structure_differs(dfa_messy, dfa_chain):
    assert not dfa_messy.is_isomorphic(dfa_chain)
    assert not dfa_messy.is_isomorphic(dfa_messy.trim())   # le puits q4 est accessible


def test_isomorphism_ignores_inaccessible_states(dfa_messy):
    accessible_part = dfa_messy.induced_subautomaton({"q0", "q1", "q2", "q4"})
    assert dfa_messy.is_isomorphic(accessible_part)        # q3 est inaccessible


def test_not_isomorphic_with_different_alphabets(dfa_chain, dfa_empty_language):
    assert not dfa_chain.is_isomorphic(dfa_empty_language)


def test_isomorphism_needs_deterministic_automata(nfa_ends_with_a):
    with pytest.raises(NotImplementedError):
        nfa_ends_with_a.is_isomorphic(nfa_ends_with_a)


# --- 38. langage universel -------------------------------------------------------------------------
def test_is_universal(dfa_all, dfa_messy, dfa_empty_language, dfa_ends_with_a):
    assert dfa_all.is_universal()
    assert not dfa_messy.is_universal()
    assert not dfa_empty_language.is_universal()
    assert not dfa_ends_with_a.is_universal()


def test_is_universal_with_nfa():
    nfa = ExtendedNFA(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {"a": {"q0"}}},
        initial_state="q0",
        final_states={"q0"},
    )
    assert nfa.is_universal()


def test_union_of_language_and_complement_is_universal(dfa_ends_with_a):
    union = dfa_ends_with_a.product(dfa_ends_with_a.complement(), lambda a, b: a or b)
    assert union.is_universal()
