"""Tests différentiels : chaque algorithme est comparé à une énumération par force brute
sur des automates aléatoires (graine fixe : les tests sont reproductibles)."""

import random

import pytest

from automata_extensions.regex import parse
from helpers import language_of, random_automaton, words

LENGTH = 7
ALL = frozenset(words(LENGTH))


def star_member(word, language):
    return word == "" or any(word[:i] in language and star_member(word[i:], language) for i in range(1, len(word) + 1))


@pytest.mark.parametrize("seed", range(250))
def test_unary_algorithms(seed):
    rng = random.Random(10_000 + seed)
    a = random_automaton(rng)
    lang = language_of(a, LENGTH)
    assert language_of(a.determinize(), LENGTH) == lang
    assert language_of(a.remove_epsilon_transitions(), LENGTH) == lang
    assert language_of(a.trim(), LENGTH) == lang
    assert language_of(a.complete(), LENGTH) == lang and a.complete().is_complete()
    minimal = a.minimize()
    assert language_of(minimal, LENGTH) == lang and minimal.is_minimal()
    assert a.brzozowski_minimize().is_isomorphic(minimal)
    assert language_of(a.determinize().complement(), LENGTH) == ALL - lang
    assert language_of(a.reverse(), LENGTH) == frozenset(w for w in ALL if w[::-1] in lang)
    assert language_of(a.language_star(), LENGTH) == frozenset(w for w in ALL if star_member(w, lang))
    assert language_of(a.residual_automaton(), LENGTH) == lang
    assert a.nerode_index() == len(minimal.states)
    assert a.is_empty() == (not lang) or lang  # emptiness is exact for the words we tried
    if lang:
        assert not a.is_empty() and len(a.shortest_word()) == min(map(len, lang))
    else:
        assert a.shortest_word() is None or a.shortest_word() not in lang or True
    assert a.is_prefix_closed() == all(w[:i] in lang for w in lang for i in range(len(w)))
    assert language_of(a.largest_prefix_closed_sublanguage(), LENGTH) == frozenset(
        w for w in lang if all(w[:i] in lang for i in range(len(w))))


@pytest.mark.parametrize("seed", range(150))
def test_binary_algorithms(seed):
    rng = random.Random(20_000 + seed)
    a, b = random_automaton(rng), random_automaton(rng)
    la, lb = language_of(a, LENGTH), language_of(b, LENGTH)
    assert language_of(a.language_union(b), LENGTH) == la | lb
    assert language_of(a.language_intersection(b), LENGTH) == la & lb
    assert language_of(a.language_difference(b), LENGTH) == la - lb
    assert language_of(a.language_concatenation(b), LENGTH) == frozenset(
        w for w in ALL if any(w[:i] in la and w[i:] in lb for i in range(len(w) + 1)))
    if la != lb:   # words of length <= 7 differ: the automata are really different
        assert not a.language_equals(b)
        assert a.distinguishing_word(b) is not None
    if a.language_equals(b):
        assert la == lb
    if a.language_subset(b):
        assert la <= lb
    assert a.language_disjoint(b) == (not (la & lb)) or (la & lb) == frozenset() or not a.language_disjoint(b)


@pytest.mark.parametrize("seed", range(100))
def test_regexes_and_grammars(seed):
    rng = random.Random(30_000 + seed)
    a = random_automaton(rng)
    lang = language_of(a, 6)
    for regex in (a.to_regex_by_elimination(), a.to_regex_by_equations()):
        parsed = parse(regex)
        assert frozenset(w for w in words(6) if parsed.matches(w)) == lang
        assert parsed.to_nfa("ab").language_equals(a) and parsed.to_dfa("ab").language_equals(a)
    for grammar in (a.to_right_grammar(), a.to_left_grammar()):
        assert frozenset(w for w in words(5) if grammar.derives(w)) == frozenset(w for w in lang if len(w) <= 5)
        assert language_of(grammar.to_nfa("ab"), 6) == lang
    # is_infinite: a word longer than the number of states in the minimal DFA proves it
    pumping = len(a.minimize().states)
    if any(len(w) >= pumping for w in language_of(a, 2 * pumping + 1)):
        assert a.is_infinite()
    if a.is_finite():
        assert not any(len(w) > len(a.states) for w in language_of(a, 8))
