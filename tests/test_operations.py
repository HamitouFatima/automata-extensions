"""Tests du lot 7 : union, intersection, différence, concaténation, étoile, quotients.

Chaque opération est vérifiée sur TOUS les mots courts, avec pour oracle
l'acceptation des automates d'origine.
"""

import itertools

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA

OPERANDS = ["dfa_chain", "dfa_messy", "dfa_all", "dfa_ends_with_a", "nfa_ends_with_a",
            "dfa_finite", "dfa_prefix_closed"]


def words(length, alphabet="ab"):
    for size in range(length + 1):
        for letters in itertools.product(alphabet, repeat=size):
            yield "".join(letters)


def star_member(automaton, word):
    """Oracle de l'étoile : w est vide ou se découpe en un mot non vide de L suivi d'un mot de L*."""
    return word == "" or any(
        automaton.accepts_input(word[:cut]) and star_member(automaton, word[cut:])
        for cut in range(1, len(word) + 1)
    )


def concat_member(first, second, word):
    return any(
        first.accepts_input(word[:cut]) and second.accepts_input(word[cut:])
        for cut in range(len(word) + 1)
    )


# --- 42, 43, 44. union, intersection, différence -------------------------------------------
@pytest.mark.parametrize("left", OPERANDS)
@pytest.mark.parametrize("right", ["dfa_chain", "dfa_ends_with_a", "nfa_ends_with_a", "dfa_cycle"])
def test_boolean_operations_match_the_oracle(left, right, request):
    first, second = request.getfixturevalue(left), request.getfixturevalue(right)
    union = first.language_union(second)
    inter = first.language_intersection(second)
    diff = first.language_difference(second)
    for word in words(6):
        a, b = first.accepts_input(word), second.accepts_input(word)
        assert union.accepts_input(word) == (a or b)
        assert inter.accepts_input(word) == (a and b)
        assert diff.accepts_input(word) == (a and not b)


def test_boolean_operations_return_complete_dfa(dfa_chain, dfa_messy):
    for result in (dfa_chain.language_union(dfa_messy),
                   dfa_chain.language_intersection(dfa_messy),
                   dfa_chain.language_difference(dfa_messy)):
        assert isinstance(result, ExtendedDFA) and result.is_complete()


def test_de_morgan(dfa_chain, dfa_ends_with_a):
    """complément(A U B) = complément(A) inter complément(B)."""
    left = dfa_chain.language_union(dfa_ends_with_a).complement()
    right = dfa_chain.complement().language_intersection(dfa_ends_with_a.complement())
    assert left.language_equals(right)


def test_difference_and_inclusion(dfa_chain, dfa_all, dfa_messy):
    assert dfa_chain.language_difference(dfa_all).is_empty()          # chain inclus dans all
    assert not dfa_all.language_difference(dfa_chain).is_empty()
    assert dfa_chain.language_difference(dfa_chain).is_empty()
    assert dfa_chain.language_intersection(dfa_messy).is_empty()      # disjoints


def test_union_is_commutative(dfa_chain, dfa_messy):
    assert dfa_chain.language_union(dfa_messy).language_equals(dfa_messy.language_union(dfa_chain))


def test_operations_do_not_modify_operands(dfa_chain, dfa_messy):
    dfa_chain.language_union(dfa_messy)
    dfa_chain.language_difference(dfa_messy)
    assert len(dfa_chain.states) == 3 and len(dfa_messy.states) == 5


# --- 45. concaténation ---------------------------------------------------------------------------
@pytest.mark.parametrize("left", OPERANDS)
@pytest.mark.parametrize("right", ["dfa_chain", "dfa_ends_with_a", "dfa_finite", "nfa_ends_with_a"])
def test_concatenation_matches_the_oracle(left, right, request):
    first, second = request.getfixturevalue(left), request.getfixturevalue(right)
    result = first.language_concatenation(second)
    for word in words(6):
        assert result.accepts_input(word) == concat_member(first, second, word)


def test_concatenation_is_an_nfa_with_tagged_states(dfa_chain, dfa_finite):
    result = dfa_chain.language_concatenation(dfa_finite)
    assert isinstance(result, ExtendedNFA)
    assert (0, "q0") in result.states and (1, "q2") in result.states
    assert result.initial_state == (0, "q0")


def test_concatenation_with_itself(dfa_finite):
    result = dfa_finite.language_concatenation(dfa_finite)       # {ab} . {ab} = {abab}
    assert result.accepts_input("abab")
    assert not result.accepts_input("ab") and not result.accepts_input("")


def test_concatenation_with_empty_language_is_empty(dfa_chain):
    empty = ExtendedDFA(states={"q"}, input_symbols={"a", "b"},
                        transitions={"q": {"a": "q", "b": "q"}},
                        initial_state="q", final_states=set())
    assert dfa_chain.language_concatenation(empty).is_empty()
    assert empty.language_concatenation(dfa_chain).is_empty()


# --- 46. étoile de Kleene --------------------------------------------------------------------------
@pytest.mark.parametrize("name", OPERANDS + ["dfa_cycle", "nfa_epsilon"])
def test_star_matches_the_oracle(name, request):
    automaton = request.getfixturevalue(name)
    star = automaton.language_star()
    for word in words(6, sorted(automaton.input_symbols)):
        assert star.accepts_input(word) == star_member(automaton, word)


def test_star_accepts_the_empty_word_even_if_the_language_does_not(dfa_chain):
    assert not dfa_chain.accepts_input("")
    star = dfa_chain.language_star()
    assert star.accepts_input("") and star.accepts_input("ababa") and not star.accepts_input("b")


def test_star_of_empty_language_is_only_the_empty_word(dfa_empty_language):
    star = dfa_empty_language.language_star()
    assert star.accepts_input("") and not star.accepts_input("a")


def test_star_adds_a_fresh_initial_and_final_state(dfa_chain):
    star = dfa_chain.language_star()
    assert isinstance(star, ExtendedNFA)
    assert star.initial_state == "start" and star.final_states == frozenset({"start"})
    assert len(star.states) == 4 and len(dfa_chain.states) == 3


def test_star_is_idempotent(dfa_chain):
    once = dfa_chain.language_star()
    assert once.language_star().language_equals(once)


# --- 47. quotient à gauche -----------------------------------------------------------------------------
@pytest.mark.parametrize("name", OPERANDS + ["nfa_epsilon", "nfa_eps_cycle"])
def test_left_quotient_matches_the_oracle(name, request):
    automaton = request.getfixturevalue(name)
    alphabet = sorted(automaton.input_symbols)
    for prefix in ("", "a", "b", "ab", "ba", "aab"):
        if not set(prefix) <= set(alphabet):
            continue                                              # lettre hors alphabet
        quotient = automaton.left_quotient_by_word(prefix)
        for word in words(5, alphabet):
            assert quotient.accepts_input(word) == automaton.accepts_input(prefix + word)


def test_left_quotient_examples(dfa_chain):                       # L = a b a*
    by_a = dfa_chain.left_quotient_by_word("a")                   # b a*
    assert by_a.accepts_input("b") and by_a.accepts_input("baa")
    assert not by_a.accepts_input("") and not by_a.accepts_input("ab")
    by_ab = dfa_chain.left_quotient_by_word("ab")                 # a*
    assert by_ab.accepts_input("") and by_ab.accepts_input("aaa") and not by_ab.accepts_input("b")
    assert dfa_chain.left_quotient_by_word("b").is_empty()        # bloqué : langage vide
    assert dfa_chain.left_quotient_by_word("").language_equals(dfa_chain)


def test_left_quotient_unknown_symbol(dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.left_quotient_by_word("c")


def test_left_quotient_does_not_modify_the_automaton(dfa_chain):
    dfa_chain.left_quotient_by_word("a")
    assert len(dfa_chain.states) == 3 and dfa_chain.initial_state == "q0"


# --- 48. quotient à droite -----------------------------------------------------------------------------------
@pytest.mark.parametrize("name", OPERANDS + ["nfa_epsilon", "nfa_eps_cycle"])
def test_right_quotient_matches_the_oracle(name, request):
    automaton = request.getfixturevalue(name)
    alphabet = sorted(automaton.input_symbols)
    for suffix in ("", "a", "b", "ab", "ba", "aba"):
        if not set(suffix) <= set(alphabet):
            continue                                              # lettre hors alphabet
        quotient = automaton.right_quotient_by_word(suffix)
        for word in words(5, alphabet):
            assert quotient.accepts_input(word) == automaton.accepts_input(word + suffix)


def test_right_quotient_examples(dfa_chain):                      # L = a b a*
    by_b = dfa_chain.right_quotient_by_word("b")                  # {a}
    assert by_b.accepts_input("a")
    assert not by_b.accepts_input("") and not by_b.accepts_input("ab") and not by_b.accepts_input("aa")
    assert dfa_chain.right_quotient_by_word("a").language_equals(dfa_chain)
    assert dfa_chain.right_quotient_by_word("").language_equals(dfa_chain)


def test_quotients_commute(dfa_ends_with_a):
    """(u^-1 L) v^-1 = u^-1 (L v^-1)."""
    one = dfa_ends_with_a.left_quotient_by_word("ab").right_quotient_by_word("a")
    two = dfa_ends_with_a.right_quotient_by_word("a").left_quotient_by_word("ab")
    assert one.language_equals(two)


# --- erreurs communes ----------------------------------------------------------------------------------------------
def test_different_alphabets_are_rejected(dfa_chain, dfa_empty_language):
    for operation in ("language_union", "language_intersection", "language_difference",
                      "language_concatenation"):
        with pytest.raises(ValueError):
            getattr(dfa_chain, operation)(dfa_empty_language)


def test_plain_automata_lib_object_is_rejected(dfa_chain):
    from automata.fa.dfa import DFA
    plain = DFA(states={"s"}, input_symbols={"a", "b"},
                transitions={"s": {"a": "s", "b": "s"}}, initial_state="s", final_states={"s"})
    for operation in ("language_union", "language_concatenation"):
        with pytest.raises(TypeError):
            getattr(dfa_chain, operation)(plain)


def test_composition_of_operations(dfa_chain, dfa_ends_with_a):
    """(A . B)* inter non(B) se calcule sans erreur et reste cohérent."""
    result = dfa_chain.language_concatenation(dfa_ends_with_a).language_star()
    result = result.language_difference(dfa_ends_with_a.complement())
    assert result.accepts_input("aba") and not result.accepts_input("b")
