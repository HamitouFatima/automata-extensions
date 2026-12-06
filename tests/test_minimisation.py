"""Tests du lot 5 : préfixe clos, états distinguables, classes de Nerode, minimisation."""

import pytest

from automata_extensions.fa import ExtendedDFA


def _classes_from_pairs(classes, pairs):
    """Reconstruit les classes d'équivalence à partir des paires distinguables."""
    states = frozenset().union(*classes)
    return frozenset(
        frozenset(p for p in states if p == q or frozenset({p, q}) not in pairs)
        for q in states
    )


# --- 27. langage préfixe clos -------------------------------------------------------
def test_is_prefix_closed(dfa_prefix_closed, dfa_all, dfa_empty_language):
    assert dfa_prefix_closed.is_prefix_closed()
    assert dfa_all.is_prefix_closed()
    assert dfa_empty_language.is_prefix_closed()           # vacuité


def test_is_not_prefix_closed(dfa_chain, dfa_not_prefix_closed, nfa_ends_with_a):
    assert not dfa_chain.is_prefix_closed()                # q0 est utile mais non final
    assert not dfa_not_prefix_closed.is_prefix_closed()    # aa accepté, a rejeté
    assert not nfa_ends_with_a.is_prefix_closed()          # via la déterminisation


# --- 28. plus grand sous-langage préfixe clos -------------------------------------------
def test_largest_prefix_closed_sublanguage(dfa_not_prefix_closed):
    core = dfa_not_prefix_closed.largest_prefix_closed_sublanguage()
    assert core.states == frozenset({"s0", "s3"})          # s1 et s2 supprimés
    assert core.is_prefix_closed()
    assert core.accepts_input("") and core.accepts_input("bbb")
    assert not core.accepts_input("aa") and not core.accepts_input("a")
    assert core.language_subset(dfa_not_prefix_closed)     # c'est un sous-langage
    assert len(dfa_not_prefix_closed.states) == 4          # l'original est intact


def test_largest_prefix_closed_sublanguage_when_empty_word_rejected(dfa_chain):
    core = dfa_chain.largest_prefix_closed_sublanguage()
    assert core.is_empty() and len(core.states) == 1


def test_prefix_closed_language_is_its_own_core(dfa_prefix_closed):
    core = dfa_prefix_closed.largest_prefix_closed_sublanguage()
    assert core.language_equals(dfa_prefix_closed)


# --- 29. états distinguables -----------------------------------------------------------------
def test_distinguishable_pairs(dfa_parity):
    assert dfa_parity.distinguishable_pairs() == frozenset({
        frozenset({"e0", "o1"}), frozenset({"e0", "o3"}),
        frozenset({"e2", "o1"}), frozenset({"e2", "o3"}),
    })


def test_distinguishable_pairs_of_minimal_dfa_are_all_pairs(dfa_ends_with_a):
    assert dfa_ends_with_a.distinguishable_pairs() == frozenset({frozenset({"s0", "s1"})})


# --- 30. classes de Myhill-Nerode ----------------------------------------------------------------
def test_nerode_classes(dfa_parity):
    assert dfa_parity.nerode_classes() == frozenset({
        frozenset({"e0", "e2"}), frozenset({"o1", "o3"}),
    })


def test_two_algorithms_agree(dfa_parity, dfa_messy, dfa_chain, dfa_ends_with_a, nfa_ends_with_a):
    """Moore (partition) et table de marquage (paires) donnent les mêmes classes."""
    for automaton in (dfa_parity, dfa_messy, dfa_chain, dfa_ends_with_a, nfa_ends_with_a):
        classes = automaton.nerode_classes()
        pairs = automaton.distinguishable_pairs()
        assert _classes_from_pairs(classes, pairs) == classes


def test_nerode_classes_merge_dead_states(dfa_messy):
    classes = dfa_messy.nerode_classes()
    assert frozenset({"q4", "sink"}) in classes            # deux états morts équivalents


# --- 31. automate minimal ---------------------------------------------------------------------------------
def test_is_minimal(dfa_ends_with_a, dfa_all, dfa_chain, dfa_empty_language, dfa_parity_small):
    for automaton in (dfa_ends_with_a, dfa_all, dfa_chain, dfa_empty_language, dfa_parity_small):
        assert automaton.is_minimal()


def test_is_not_minimal(dfa_parity, dfa_messy):
    assert not dfa_parity.is_minimal()                     # états équivalents
    assert not dfa_messy.is_minimal()                      # q3 inaccessible, q4 mort


def test_is_minimal_needs_deterministic(nfa_ends_with_a):
    with pytest.raises(NotImplementedError):
        nfa_ends_with_a.is_minimal()


# --- 32. minimisation ------------------------------------------------------------------------------------------
def test_minimize_merges_equivalent_states(dfa_parity):
    minimal = dfa_parity.minimize()
    assert isinstance(minimal, ExtendedDFA)
    assert len(minimal.states) == 2
    assert minimal.is_minimal()
    assert minimal.language_equals(dfa_parity)
    assert len(dfa_parity.states) == 4                     # l'original est intact


def test_minimize_removes_inaccessible_and_dead_duplicates(dfa_messy):
    minimal = dfa_messy.minimize()
    assert len(minimal.states) == 4                        # q0, q1, q2 et un seul état mort
    assert minimal.is_complete() and minimal.is_minimal()
    assert minimal.accepts_input("aa") and minimal.accepts_input("aaa")
    for word in ("", "a", "b", "ab"):
        assert not minimal.accepts_input(word)
    assert minimal.language_equals(dfa_messy)


def test_minimal_dfa_is_unique_up_to_renaming(dfa_parity, dfa_parity_small):
    assert dfa_parity.minimize().is_isomorphic(dfa_parity_small.minimize())


def test_minimize_nfa(nfa_ends_with_a, dfa_ends_with_a):
    minimal = nfa_ends_with_a.minimize()
    assert len(minimal.states) == 2
    assert minimal.is_isomorphic(dfa_ends_with_a)          # unicité du DFA minimal


def test_minimize_is_idempotent(dfa_messy):
    minimal = dfa_messy.minimize()
    assert minimal.minimize().is_isomorphic(minimal)


def test_minimize_composes_with_other_methods(nfa_epsilon):
    result = nfa_epsilon.remove_epsilon_transitions().minimize()
    assert result.accepts_input("a") and not result.accepts_input("aa")


# --- 50. algorithme de Brzozowski ------------------------------------------------------------------
@pytest.mark.parametrize("name", [
    "dfa_parity", "dfa_messy", "dfa_chain", "dfa_cycle", "dfa_finite", "dfa_all",
    "dfa_ends_with_a", "dfa_not_prefix_closed", "dfa_empty_language",
    "nfa_epsilon", "nfa_eps_cycle", "nfa_eps_tail", "nfa_ends_with_a",
])
def test_brzozowski_gives_the_same_minimal_dfa(name, request):
    """Deux chemins très différents (Moore et double miroir) donnent le même DFA minimal."""
    automaton = request.getfixturevalue(name)
    brzozowski = automaton.brzozowski_minimize()
    assert brzozowski.is_isomorphic(automaton.minimize())
    assert brzozowski.is_minimal()


def test_brzozowski_keeps_the_language(dfa_parity):
    assert dfa_parity.brzozowski_minimize().language_equals(dfa_parity)
