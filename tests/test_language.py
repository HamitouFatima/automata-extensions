"""Tests : classe Language."""

import doctest
import random

import pytest

import automata_extensions.language as language_module
from automata_extensions import Grammar, Language
from automata_extensions.fa import ExtendedDFA
from helpers import language_of, random_automaton, words


def test_doctests():
    assert doctest.testmod(language_module).failed == 0


def test_construction_and_membership():
    L = Language.from_regex("(a|b)*abb")
    assert L.accepts("aabb") and "abb" in L and "ab" not in L
    assert L.alphabet == {"a", "b"} and L.index() == 4


def test_equality_is_semantic_and_hashable():
    assert Language.from_regex("(a|b)*") == Language.from_regex("(a*b*)*")
    assert Language.from_regex("a*") != Language.from_regex("a+")
    assert len({Language.from_regex("a|b"), Language.from_regex("b|a")}) == 1


def test_immutable():
    L = Language.from_regex("a")
    with pytest.raises(AttributeError):
        L.x = 1
    with pytest.raises(AttributeError):
        del L._dfa


def test_special_languages():
    assert Language.empty("ab").is_empty()
    assert Language.epsilon("ab").accepts("") and not Language.epsilon("ab").accepts("a")
    assert Language.universal("ab").is_universal()
    assert Language.from_words({"ab", "ba"}, "ab").is_finite()


def test_operators():
    a, b = Language.from_regex("a*", "ab"), Language.from_regex("b*", "ab")
    assert (a | b) == Language.from_regex("a*|b*", "ab")
    assert (a & b) == Language.epsilon("ab")
    assert (a - b) == Language.from_regex("aa*", "ab")
    assert (a + b) == Language.from_regex("a*b*", "ab")
    assert (~a).accepts("b") and not (~a).accepts("aa")
    assert (a ^ b) == (a | b) - (a & b)
    assert a.shuffle(b) == Language.universal("ab")
    assert a.star() == a and a.plus() == a
    assert Language.from_regex("ab", "ab").reverse() == Language.from_regex("ba", "ab")
    assert a <= Language.universal("ab") and Language.universal("ab") >= b


def test_quotients():
    L = Language.from_regex("(a|b)*ab", "ab")
    assert L.left_quotient("a") == Language.from_regex("(a|b)*ab|b", "ab")
    assert L.right_quotient("b") == Language.from_regex("(a|b)*a", "ab")
    assert L.left_quotient(Language.from_regex("a*", "ab")).accepts("b")
    assert L.right_quotient(Language.from_regex("b", "ab")) == L.right_quotient("b")


def test_alphabet_mismatch_is_an_error():
    a, b = Language.from_regex("a"), Language.from_regex("ab")
    with pytest.raises(ValueError, match="alphabet"):
        a | b
    assert (a.with_alphabet("ab") | b) == Language.from_regex("a|ab", "ab")
    with pytest.raises(ValueError):
        b.with_alphabet("a")
    with pytest.raises(TypeError):
        a | "a"


def test_conversions_round_trip():
    L = Language.from_regex("a(b|c)*", "abc")
    for method in ("elimination", "equations", "gnfa"):
        assert Language.from_regex(L.to_regex(method), "abc") == L
    assert Language.from_grammar(L.to_grammar(), "abc") == L
    assert Language.from_automaton(L.to_nfa()) == L
    assert isinstance(L.to_dfa(), ExtendedDFA) and isinstance(L.to_grammar(), Grammar)
    assert Language.from_grammar(Grammar.parse("S -> a S | b"), "ab").accepts("aab")
    with pytest.raises(ValueError):
        Language.from_grammar(Grammar.parse("S -> a S b | ε"))      # not regular


def test_empty_and_epsilon_conversions():
    assert str(Language.empty("ab").to_regex()) == "∅"
    assert str(Language.epsilon("ab").to_regex()) == "ε"
    assert Language.empty("ab").to_grammar().derives("") is False


def test_words_enumeration():
    assert list(Language.from_regex("a*b", "ab").words(3)) == ["b", "ab", "aab"]
    assert list(Language.from_words({"ba", "ab", ""}, "ab").words()) == ["", "ab", "ba"]
    assert list(Language.empty("a").words(4)) == []
    with pytest.raises(ValueError):
        list(Language.from_regex("a*").words())


def test_algebra_wrappers():
    L = Language.from_regex("(ab)*", "ab")
    assert len(L.nerode_classes()) == L.index() == 3
    assert L.syntactic_monoid() is not None


@pytest.mark.parametrize("seed", range(30))
def test_operations_match_brute_force(seed):
    rng = random.Random(seed)
    x, y = random_automaton(rng), random_automaton(rng)
    X, Y = Language(x), Language(y)
    lx, ly = language_of(x), language_of(y)
    assert language_of((X | Y).to_dfa()) == lx | ly
    assert language_of((X & Y).to_dfa()) == lx & ly
    assert language_of((X - Y).to_dfa()) == lx - ly
    assert language_of((~X).to_dfa()) == frozenset(words(6)) - lx
    assert language_of(X.reverse().to_dfa()) == frozenset(w for w in words(6) if w[::-1] in lx)
    assert (X == Y) == (lx == ly or X == Y)          # equality never contradicts brute force
    assert X.is_subset(Y) == (X <= Y)
    if X == Y:
        assert lx == ly
