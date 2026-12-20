"""Tests : shuffle, différence symétrique, quotients par un langage."""

import random

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.regex import parse
from helpers import language_of, random_automaton, words


def dfa_of(text, alphabet="ab"):
    return parse(text).to_dfa(alphabet)


def shuffles(u, v):
    """Oracle : tous les entrelacements de u et v (ensemble de mots)."""
    if not u:
        return {v}
    if not v:
        return {u}
    return {u[0] + w for w in shuffles(u[1:], v)} | {v[0] + w for w in shuffles(u, v[1:])}


# --- shuffle ---------------------------------------------------------------------------------
def test_shuffle_of_two_words():
    result = dfa_of("ab", "abc").language_shuffle(dfa_of("c", "abc"))
    assert {w for w in words(4, "abc") if result.accepts_input(w)} == {"abc", "acb", "cab"}


def test_shuffle_keeps_the_order_inside_each_word():
    result = dfa_of("ab").language_shuffle(dfa_of("ab"))
    accepted = {w for w in words(5) if result.accepts_input(w)}
    assert accepted == shuffles("ab", "ab") == {"abab", "aabb", "abab", "aabb"}   # {aabb, abab}
    assert "baab" not in accepted          # each b must come after its own a
    assert "aabb" in accepted and "abab" in accepted


def test_shuffle_is_a_regular_language_with_closed_form():
    # shuffle(a*, b*) = every word over {a, b}
    result = dfa_of("a*").language_shuffle(dfa_of("b*"))
    assert result.is_universal()


def test_shuffle_with_empty_word_is_identity(dfa_ends_with_a):
    epsilon = dfa_of("ε")
    assert dfa_ends_with_a.language_shuffle(epsilon).language_equals(dfa_ends_with_a)
    assert epsilon.language_shuffle(dfa_ends_with_a).language_equals(dfa_ends_with_a)


def test_shuffle_with_empty_language_is_empty(dfa_ends_with_a):
    empty = ExtendedDFA(states={"q"}, input_symbols={"a", "b"},
                        transitions={"q": {"a": "q", "b": "q"}}, initial_state="q", final_states=set())
    assert dfa_ends_with_a.language_shuffle(empty).is_empty()


def test_shuffle_is_commutative():
    first, second = dfa_of("a(a|b)*"), dfa_of("(ab)*")
    assert first.language_shuffle(second).language_equals(second.language_shuffle(first))


def test_shuffle_handles_epsilon_transitions():
    first = parse("a*b").to_nfa("ab")         # Thompson NFA: full of ε-edges
    second = parse("ba").to_nfa("ab")
    result = first.language_shuffle(second)
    for u in ("b", "ab", "aab"):
        for w in shuffles(u, "ba"):
            assert result.accepts_input(w), w


@pytest.mark.parametrize("seed", range(40))
def test_shuffle_against_brute_force(seed):
    rng = random.Random(seed)
    first, second = random_automaton(rng), random_automaton(rng)
    result = first.language_shuffle(second)
    left, right = language_of(first, 5), language_of(second, 5)
    expected = {w for u in left for v in right for w in shuffles(u, v) if len(w) <= 5}
    assert {w for w in words(5) if result.accepts_input(w)} == expected


def test_shuffle_rejects_different_alphabets(dfa_ends_with_a):
    other = parse("a").to_dfa("a")
    with pytest.raises(ValueError):
        dfa_ends_with_a.language_shuffle(other)


def test_shuffle_rejects_non_automaton(dfa_ends_with_a):
    with pytest.raises(TypeError):
        dfa_ends_with_a.language_shuffle("ab")


def test_shuffle_does_not_modify_operands(dfa_ends_with_a, dfa_chain):
    left_before, right_before = repr(dfa_ends_with_a), repr(dfa_chain)
    dfa_ends_with_a.language_shuffle(dfa_ends_with_a)
    assert repr(dfa_ends_with_a) == left_before and repr(dfa_chain) == right_before


def test_shuffle_returns_nfa(dfa_ends_with_a):
    assert isinstance(dfa_ends_with_a.language_shuffle(dfa_ends_with_a), ExtendedNFA)


# --- différence symétrique -----------------------------------------------------------------
@pytest.mark.parametrize("seed", range(20))
def test_symmetric_difference(seed):
    rng = random.Random(seed)
    first, second = random_automaton(rng), random_automaton(rng)
    result = first.language_symmetric_difference(second)
    assert language_of(result) == language_of(first) ^ language_of(second)


# --- quotients par un langage ----------------------------------------------------------------
@pytest.mark.parametrize("seed", range(40))
def test_left_quotient_by_language(seed):
    rng = random.Random(1000 + seed)
    dividend, divisor = random_automaton(rng), random_automaton(rng)
    result = dividend.language_left_quotient(divisor)
    big = language_of(dividend, 11)
    prefixes = language_of(divisor, 5)
    expected = {w for w in words(5) if any(u + w in big for u in prefixes)}
    assert {w for w in words(5) if result.accepts_input(w)} == expected


@pytest.mark.parametrize("seed", range(40))
def test_right_quotient_by_language(seed):
    rng = random.Random(2000 + seed)
    dividend, divisor = random_automaton(rng), random_automaton(rng)
    result = dividend.language_right_quotient(divisor)
    big = language_of(dividend, 11)
    suffixes = language_of(divisor, 5)
    expected = {w for w in words(5) if any(w + v in big for v in suffixes)}
    assert {w for w in words(5) if result.accepts_input(w)} == expected


def test_quotient_by_language_known_example():
    # u^-1 L for u in a*, L = (a|b)*ab: "b" works (a·b ∈ L) but "a" does not (no a^k·a is in L)
    result = dfa_of("(a|b)*ab").language_left_quotient(dfa_of("a*"))
    assert result.accepts_input("b") and result.accepts_input("ab") and not result.accepts_input("a")


def test_quotient_by_singleton_language_is_quotient_by_word():
    dividend = dfa_of("(a|b)*ab")
    by_language = dividend.language_left_quotient(dfa_of("ba"))
    by_word = dividend.left_quotient_by_word("ba")
    assert by_language.language_equals(by_word)


def test_quotients_reject_different_alphabets(dfa_ends_with_a):
    with pytest.raises(ValueError):
        dfa_ends_with_a.language_left_quotient(parse("a").to_dfa("a"))
    with pytest.raises(ValueError):
        dfa_ends_with_a.language_right_quotient(parse("a").to_dfa("a"))
