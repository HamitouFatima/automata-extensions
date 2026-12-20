"""Tests : firstpos / lastpos / followpos et automate de Glushkov."""

import pytest

from automata_extensions.regex import parse
from helpers import words


def test_textbook_example():
    r = parse("(a|b)*abb")
    assert r.positions() == ("a", "b", "a", "b", "b")
    assert r.firstpos() == {1, 2, 3} and r.lastpos() == {5}
    assert r.followpos() == {1: {1, 2, 3}, 2: {1, 2, 3}, 3: {4}, 4: {5}, 5: set()}


def test_epsilon_empty_and_symbol():
    assert parse("ε").firstpos() == frozenset() and parse("∅").lastpos() == frozenset()
    assert parse("a").firstpos() == parse("a").lastpos() == {1}


@pytest.mark.parametrize("text", ["a", "ab", "a|b", "a*", "(ab)*", "a*b*", "(a|b)*abb", "a?b+", "(a|ε)b", "(ab|a)*b"])
def test_glushkov_matches_regex(text):
    r = parse(text)
    nfa = r.to_glushkov_nfa("ab")
    assert len(nfa.states) == len(r.positions()) + 1
    assert not any(symbol == "" for _s, _t, symbol in nfa._edges())      # no ε-edge
    for w in words(6):
        assert nfa.accepts_input(w) == r.matches(w), (text, w)


def test_glushkov_empty_and_epsilon_need_alphabet():
    with pytest.raises(ValueError):
        parse("ε").to_glushkov_nfa()
    assert parse("ε").to_glushkov_nfa("a").accepts_input("")
    assert parse("∅").to_glushkov_nfa("a").is_empty()
