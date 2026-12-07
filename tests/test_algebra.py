"""Tests du lot 10 : classes de Myhill-Nerode, automate résiduel, morphismes, monoïde syntaxique."""

import dataclasses
import itertools

import pytest

from automata_extensions.algebra import NerodeClass, SyntacticMonoid
from automata_extensions.fa import ExtendedDFA, ExtendedNFA

AUTOMATA = [
    "dfa_chain", "dfa_messy", "dfa_cycle", "dfa_finite", "dfa_parity", "dfa_all",
    "dfa_ends_with_a", "dfa_prefix_closed", "dfa_not_prefix_closed", "dfa_empty_language",
    "nfa_epsilon", "nfa_eps_cycle", "nfa_eps_tail", "nfa_ends_with_a",
]
SMALL = ["dfa_parity", "dfa_chain", "dfa_messy", "dfa_ends_with_a", "dfa_finite",
         "dfa_all", "dfa_empty_language", "dfa_one_b", "dfa_mod3"]


def words(alphabet, length):
    for size in range(length + 1):
        for letters in itertools.product(sorted(alphabet), repeat=size):
            yield "".join(letters)


# --- 59. classes de Myhill-Nerode du langage -----------------------------------------------------
def test_classes_of_a_b_a_star(dfa_chain):                        # L = a b a*
    classes = dfa_chain.myhill_nerode_classes()
    assert [c.representative for c in classes] == ["", "a", "b", "ab"]
    assert [c.label for c in classes] == ["ε", "a", "b", "ab"]
    assert [c.is_final for c in classes] == [False, False, False, True]
    assert all(isinstance(c, NerodeClass) for c in classes)


def test_parity_has_two_classes(dfa_parity):
    classes = dfa_parity.myhill_nerode_classes()
    assert [(c.representative, c.is_final) for c in classes] == [("", True), ("a", False)]


def test_trivial_languages_have_one_class(dfa_all, dfa_empty_language):
    assert dfa_all.nerode_index() == 1 and dfa_empty_language.nerode_index() == 1
    assert dfa_all.myhill_nerode_classes()[0].is_final
    assert not dfa_empty_language.myhill_nerode_classes()[0].is_final


@pytest.mark.parametrize("name", AUTOMATA)
def test_number_of_classes_is_the_size_of_the_minimal_dfa(name, request):
    """Deux calculs indépendants : quotients du langage (lot 10) et partition des états (lot 5)."""
    automaton = request.getfixturevalue(name)
    assert automaton.nerode_index() == len(automaton.minimize().states)


@pytest.mark.parametrize("name", ["dfa_chain", "dfa_parity", "dfa_ends_with_a", "nfa_epsilon"])
def test_classes_partition_all_words(name, request):
    """Chaque mot court est équivalent à exactement un représentant."""
    automaton = request.getfixturevalue(name)
    classes = automaton.myhill_nerode_classes()
    for word in words(automaton.input_symbols, 4):
        quotient = automaton.left_quotient_by_word(word)
        matching = [c for c in classes if c.quotient.language_equals(quotient)]
        assert len(matching) == 1, word


@pytest.mark.parametrize("name", ["dfa_chain", "dfa_parity", "dfa_messy", "nfa_ends_with_a"])
def test_representatives_are_pairwise_inequivalent_and_shortest(name, request):
    automaton = request.getfixturevalue(name)
    classes = automaton.myhill_nerode_classes()
    for first, second in itertools.combinations(classes, 2):
        assert not first.quotient.language_equals(second.quotient)
    for shorter in words(automaton.input_symbols, 3):          # aucun mot plus court n'est équivalent
        quotient = automaton.left_quotient_by_word(shorter)
        owner = next(c for c in classes if c.quotient.language_equals(quotient))
        assert len(owner.representative) <= len(shorter)


def test_is_final_agrees_with_the_language(dfa_messy):
    for c in dfa_messy.myhill_nerode_classes():
        assert c.is_final == dfa_messy.accepts_input(c.representative)


# --- 60. automate résiduel ------------------------------------------------------------------------------
def test_residual_automaton_of_a_b_a_star(dfa_chain):
    residual = dfa_chain.residual_automaton()
    assert isinstance(residual, ExtendedDFA)
    assert residual.states == frozenset({"ε", "a", "b", "ab"})
    assert residual.initial_state == "ε" and residual.final_states == frozenset({"ab"})
    assert residual.transitions["ε"] == {"a": "a", "b": "b"}
    assert residual.transitions["a"] == {"a": "b", "b": "ab"}
    assert residual.transitions["b"] == {"a": "b", "b": "b"}          # état mort
    assert residual.transitions["ab"] == {"a": "ab", "b": "b"}


def test_residual_automaton_of_an_nfa(nfa_ends_with_a):
    residual = nfa_ends_with_a.residual_automaton()
    assert residual.transitions["ε"] == {"a": "a", "b": "ε"}
    assert residual.transitions["a"] == {"a": "a", "b": "ε"}
    assert residual.final_states == frozenset({"a"})


@pytest.mark.parametrize("name", AUTOMATA)
def test_residual_automaton_is_the_minimal_dfa(name, request):
    automaton = request.getfixturevalue(name)
    residual = automaton.residual_automaton()
    assert residual.is_complete() and residual.is_minimal()
    assert residual.language_equals(automaton)
    assert residual.is_isomorphic(automaton.minimize())            # unicité du DFA minimal
    assert residual.is_isomorphic(automaton.brzozowski_minimize())


def test_residual_states_are_readable_in_a_picture(dfa_chain):
    dot = dfa_chain.residual_automaton().dot()
    assert 'label="ab"' in dot and 'label="ε"' in dot


# --- 61. morphismes -------------------------------------------------------------------------------------------
def test_quotient_by_the_nerode_partition(dfa_parity):
    blocks = dfa_parity.nerode_classes()
    quotient, projection = dfa_parity.quotient_by(blocks)
    assert isinstance(quotient, ExtendedDFA) and len(quotient.states) == 2
    assert projection["e0"] == projection["e2"] == frozenset({"e0", "e2"})
    assert dfa_parity.is_congruence(blocks)
    assert quotient.language_equals(dfa_parity) and quotient.is_minimal()
    assert dfa_parity.is_morphism(projection, quotient, strong=True)


@pytest.mark.parametrize("name", AUTOMATA)
def test_minimal_dfa_is_a_quotient_of_the_accessible_part(name, request):
    """Théorème : le DFA minimal est le quotient de la partie accessible par la partition de Nerode."""
    automaton = request.getfixturevalue(name)
    complete = automaton.determinize().complete()
    accessible = complete.induced_subautomaton(complete.accessible_states())
    blocks = accessible.nerode_classes()
    quotient, projection = accessible.quotient_by(blocks)
    assert accessible.is_congruence(blocks)
    assert accessible.is_morphism(projection, quotient, strong=True)
    assert quotient.is_isomorphic(automaton.minimize())


def test_merging_inequivalent_states_changes_the_language(dfa_parity):
    blocks = [{"e0", "o1"}, {"e2"}, {"o3"}]                        # un état final avec un non final
    assert not dfa_parity.is_congruence(blocks)
    merged, projection = dfa_parity.quotient_by(blocks)
    assert dfa_parity.is_morphism(projection, merged)              # morphisme faible : oui
    assert not dfa_parity.is_morphism(projection, merged, strong=True)   # fort : non
    assert not merged.language_equals(dfa_parity)


def test_merging_can_keep_the_result_deterministic_but_change_the_language(dfa_chain):
    merged, _ = dfa_chain.quotient_by([{"q0", "q1"}, {"q2"}])      # q0 -a-> q1 devient une boucle
    assert isinstance(merged, ExtendedDFA)
    assert merged.accepts_input("aab") and not dfa_chain.accepts_input("aab")


def test_merging_can_create_nondeterminism(dfa_chain):
    merged, projection = dfa_chain.quotient_by([{"q0", "q2"}, {"q1"}])
    assert isinstance(merged, ExtendedNFA)                           # depuis le bloc {q0,q2}, a mène à deux blocs
    assert merged.states == frozenset({frozenset({"q0", "q2"}), frozenset({"q1"})})
    assert not dfa_chain.is_congruence([{"q0", "q2"}, {"q1"}])
    assert dfa_chain.is_morphism(projection, merged)


def test_partition_errors(dfa_chain):
    for partition in ([{"q0"}, {"q1"}],                              # q2 manque
                      [{"q0", "q1"}, {"q1", "q2"}],                  # q1 deux fois
                      [{"q0"}, {"q1"}, {"q2"}, {"zzz"}],             # état inconnu
                      [{"q0", "q1", "q2"}, set()]):                  # bloc vide
        with pytest.raises(ValueError):
            dfa_chain.quotient_by(partition)
        with pytest.raises(ValueError):
            dfa_chain.is_congruence(partition)


def test_discrete_and_trivial_partitions(dfa_parity):
    discrete = [{state} for state in dfa_parity.states]
    quotient, _ = dfa_parity.quotient_by(discrete)
    assert quotient.is_isomorphic(dfa_parity)
    assert dfa_parity.is_congruence(discrete)
    assert not dfa_parity.is_congruence([set(dfa_parity.states)])     # finals et non finals mélangés


def test_is_morphism_on_a_renaming(dfa_chain, dfa_renamed_chain):
    mapping = {"q0": "x", "q1": "y", "q2": "z"}
    assert dfa_chain.is_morphism(mapping, dfa_renamed_chain, strong=True)
    assert not dfa_chain.is_morphism({"q0": "x", "q1": "z", "q2": "z"}, dfa_renamed_chain)
    assert not dfa_chain.is_morphism({"q0": "y", "q1": "y", "q2": "z"}, dfa_renamed_chain)   # initial


def test_is_morphism_errors(dfa_chain, dfa_renamed_chain, dfa_empty_language):
    with pytest.raises(ValueError):
        dfa_chain.is_morphism({"q0": "x"}, dfa_renamed_chain)                  # q1, q2 manquent
    with pytest.raises(ValueError):
        dfa_chain.is_morphism({"q0": "x", "q1": "y", "q2": "nope"}, dfa_renamed_chain)
    with pytest.raises(ValueError):
        dfa_chain.is_morphism({"q0": "q0", "q1": "q0", "q2": "q0"}, dfa_empty_language)   # alphabets
    with pytest.raises(ValueError):
        dfa_chain.is_morphism({"q0": "x", "q1": "y", "q2": "z", "zzz": "x"}, dfa_renamed_chain)


def test_find_morphism_between_renamed_automata(dfa_chain, dfa_renamed_chain):
    mapping = dfa_chain.find_morphism(dfa_renamed_chain)
    assert mapping == {"q0": "x", "q1": "y", "q2": "z"}
    assert dfa_chain.is_morphism(mapping, dfa_renamed_chain, strong=True)


def test_find_morphism_onto_the_minimal_automaton(dfa_parity, dfa_parity_small):
    mapping = dfa_parity.find_morphism(dfa_parity_small)
    assert mapping == {"e0": "p0", "o1": "p1", "e2": "p0", "o3": "p1"}
    assert dfa_parity.is_morphism(mapping, dfa_parity_small, strong=True)
    assert dfa_parity.language_equals(dfa_parity_small)               # un morphisme fort conserve le langage


def test_no_morphism_in_the_other_direction(dfa_parity, dfa_parity_small):
    assert dfa_parity_small.find_morphism(dfa_parity) is None         # 2 états ne peuvent pas « se déplier »


def test_weak_versus_strong_morphism(dfa_chain, dfa_all):
    assert dfa_chain.find_morphism(dfa_all, strong=True) is None       # q0 non final aurait une image finale
    weak = dfa_chain.find_morphism(dfa_all, strong=False)
    assert weak == {"q0": "s", "q1": "s", "q2": "s"}
    assert dfa_chain.is_morphism(weak, dfa_all) and not dfa_chain.is_morphism(weak, dfa_all, strong=True)


def test_found_morphisms_are_always_valid(dfa_parity, dfa_parity_small, dfa_chain, dfa_renamed_chain,
                                          dfa_ends_with_a, dfa_all, dfa_messy):
    candidates = [dfa_parity, dfa_parity_small, dfa_chain, dfa_renamed_chain, dfa_ends_with_a, dfa_all, dfa_messy]
    for source in candidates:
        for target in candidates:
            if source.input_symbols != target.input_symbols:
                continue
            for strong in (True, False):
                mapping = source.find_morphism(target, strong=strong)
                if mapping is not None:
                    assert source.is_morphism(mapping, target, strong=strong)


def test_find_morphism_needs_deterministic_automata(nfa_ends_with_a, dfa_ends_with_a):
    with pytest.raises(NotImplementedError):
        nfa_ends_with_a.find_morphism(dfa_ends_with_a)


def test_morphism_tools_do_not_modify_the_automaton(dfa_parity):
    dfa_parity.quotient_by(dfa_parity.nerode_classes())
    dfa_parity.myhill_nerode_classes()
    assert len(dfa_parity.states) == 4


# --- 62. monoïde syntaxique ------------------------------------------------------------------------------------------
def test_syntactic_monoid_of_exactly_one_b(dfa_one_b):             # a* b a*
    monoid = dfa_one_b.syntactic_monoid()
    assert monoid.elements == ("ε", "b", "bb") and monoid.size == 3
    assert monoid.identity == "ε"
    assert monoid.class_of("aabaa") == "b" and monoid.class_of("abab") == "bb"
    assert monoid.multiply("b", "b") == "bb" and monoid.multiply("bb", "a") == "bb"
    assert monoid.idempotents() == ("ε", "bb")                       # bb est un zéro absorbant
    assert monoid.is_commutative() and monoid.is_aperiodic() and not monoid.is_group()
    assert monoid.accepting_elements() == ("b",)
    assert monoid.contains("aabaa") and not monoid.contains("aa") and not monoid.contains("abb")


def test_syntactic_monoid_of_parity_is_z2(dfa_parity):
    monoid = dfa_parity.syntactic_monoid()
    assert monoid.elements == ("ε", "a") and monoid.multiply("a", "a") == "ε"
    assert monoid.is_group() and monoid.is_commutative() and not monoid.is_aperiodic()
    assert monoid.accepting_elements() == ("ε",)


def test_syntactic_monoid_of_mod_3_is_z3(dfa_mod3):
    monoid = dfa_mod3.syntactic_monoid()
    assert monoid.elements == ("ε", "a", "aa") and monoid.size == 3
    assert monoid.multiply("aa", "a") == "ε" and monoid.multiply("aa", "aa") == "a"
    assert monoid.is_group() and not monoid.is_aperiodic()
    assert monoid.idempotents() == ("ε",)                            # dans un groupe, seul l'identité


def test_trivial_monoids(dfa_all, dfa_empty_language):
    for automaton in (dfa_all, dfa_empty_language):
        monoid = automaton.syntactic_monoid()
        assert monoid.size == 1 and monoid.is_group() and monoid.is_aperiodic()
    assert dfa_all.syntactic_monoid().contains("ab") and not dfa_empty_language.syntactic_monoid().contains("")


@pytest.mark.parametrize("name", SMALL)
def test_monoid_axioms(name, request):
    monoid = request.getfixturevalue(name).syntactic_monoid()
    size = monoid.size
    assert monoid.table[0] == tuple(range(size))                       # ε . x = x
    assert all(monoid.table[i][0] == i for i in range(size))           # x . ε = x
    for i, j, k in itertools.product(range(size), repeat=3):          # associativité
        assert monoid.table[monoid.table[i][j]][k] == monoid.table[i][monoid.table[j][k]]


@pytest.mark.parametrize("name", SMALL)
def test_monoid_recognises_the_language(name, request):
    automaton = request.getfixturevalue(name)
    monoid = automaton.syntactic_monoid()
    for word in words(automaton.input_symbols, 5):
        assert monoid.contains(word) == automaton.accepts_input(word), word


@pytest.mark.parametrize("name", SMALL)
def test_syntactic_equivalence_is_exactly_the_monoid_class(name, request):
    """u et v ont la même classe SSI aucun contexte (x, y) ne les distingue : x u y dans L <=> x v y dans L."""
    automaton = request.getfixturevalue(name)
    monoid = automaton.syntactic_monoid()
    contexts = list(itertools.product(list(words(automaton.input_symbols, 3)), repeat=2))
    for u, v in itertools.combinations(list(words(automaton.input_symbols, 3)), 2):
        same_class = monoid.class_of(u) == monoid.class_of(v)
        indistinguishable = all(
            automaton.accepts_input(x + u + y) == automaton.accepts_input(x + v + y) for x, y in contexts
        )
        assert same_class == indistinguishable, (u, v)


@pytest.mark.parametrize("name", SMALL)
def test_representatives_are_shortest_and_multiplication_is_concatenation(name, request):
    automaton = request.getfixturevalue(name)
    monoid = automaton.syntactic_monoid()
    for element in monoid.elements:
        word = "" if element == "ε" else element
        assert monoid.class_of(word) == element                       # le représentant est sa propre classe
    for u, v in itertools.product(words(automaton.input_symbols, 2), repeat=2):
        assert monoid.multiply(u, v) == monoid.class_of(u + v)


def test_aperiodicity_matches_the_definition(dfa_chain, dfa_parity, dfa_one_b, dfa_mod3, dfa_ends_with_a):
    for automaton in (dfa_chain, dfa_parity, dfa_one_b, dfa_mod3, dfa_ends_with_a):
        monoid = automaton.syntactic_monoid()
        by_definition = True
        for element in monoid.elements:
            word = "" if element == "ε" else element
            powers = [monoid.class_of(word * n) for n in range(monoid.size + 2)]
            by_definition &= any(powers[n] == powers[n + 1] for n in range(len(powers) - 1))
        assert monoid.is_aperiodic() == by_definition


def test_monoid_of_an_nfa_and_composition(nfa_ends_with_a, dfa_ends_with_a):
    assert nfa_ends_with_a.syntactic_monoid() == dfa_ends_with_a.syntactic_monoid()     # même langage


def test_monoid_is_the_same_for_equivalent_automata(dfa_parity, dfa_parity_small):
    assert dfa_parity.syntactic_monoid() == dfa_parity_small.syntactic_monoid()


def test_table_display(dfa_parity):
    text = dfa_parity.syntactic_monoid().format_table()
    assert text.splitlines()[0].split("|")[1].split() == ["ε", "a"]
    assert text.splitlines()[2] == "ε | ε a" and text.splitlines()[3] == "a | a ε"


def test_unknown_letter_and_immutability(dfa_parity):
    monoid = dfa_parity.syntactic_monoid()
    with pytest.raises(ValueError):
        monoid.class_of("ab")
    with pytest.raises(dataclasses.FrozenInstanceError):
        monoid.letters = ()
    assert isinstance(monoid, SyntacticMonoid) and len({monoid, dfa_parity.syntactic_monoid()}) == 1
