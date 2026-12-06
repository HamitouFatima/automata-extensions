"""Tests du lot 9 (partie 1) : grammaires, arbres de dérivation, dérivations gauche/droite."""

import dataclasses
import itertools
import shutil

import pytest

from automata_extensions.grammar import Grammar, ParseTree

needs_graphviz = pytest.mark.skipif(shutil.which("dot") is None, reason="Graphviz (dot) non installé")

ANBN = "S -> a S b | a b"                                   # a^n b^n, n >= 1 (sans ε)
ANBN_EPSILON = "S -> a S b | ε"                           # a^n b^n, n >= 0
AMBIGUOUS = "S -> S S | a"                                # ambiguë : a^n, n >= 1
EXPRESSIONS = "E -> E + T | T\nT -> T * F | F\nF -> ( E ) | a"   # récursive à gauche
PALINDROMES = "S -> a S a | b S b | a | b | ε"


def words(alphabet, length):
    for size in range(length + 1):
        for letters in itertools.product(sorted(alphabet), repeat=size):
            yield "".join(letters)


def reference_language(grammar, max_length):
    """Oracle indépendant (grammaires sans ε) : parcours des formes sentencielles de longueur <= n."""
    seen, pending, found = set(), [(grammar.start,)], set()
    while pending:
        form = pending.pop()
        if form in seen or len(form) > max_length:
            continue
        seen.add(form)
        position = next((k for k, s in enumerate(form) if s in grammar.variables), None)
        if position is None:
            found.add("".join(form))
            continue
        for variable, rhs in grammar.rules:
            if variable == form[position]:
                pending.append(form[:position] + rhs + form[position + 1:])
    return found


# --- construction et affichage ------------------------------------------------------------------
def test_parse_a_grammar():
    grammar = Grammar.parse("S -> a S | b A\nA -> b A | ε")
    assert grammar.variables == frozenset({"S", "A"})
    assert grammar.terminals == frozenset({"a", "b"})
    assert grammar.start == "S"
    assert grammar.productions == {"S": (("a", "S"), ("b", "A")), "A": (("b", "A"), ())}


def test_print_then_parse_gives_the_same_grammar():
    for text in (ANBN, ANBN_EPSILON, AMBIGUOUS, EXPRESSIONS, PALINDROMES):
        grammar = Grammar.parse(text)
        assert Grammar.parse(str(grammar)) == grammar


def test_semicolons_and_spaces():
    assert Grammar.parse("S -> a S | ε ; A -> a") == Grammar.parse("S -> aS | ε\nA -> a")


def test_a_long_variable_name_alone_is_one_symbol():
    grammar = Grammar.parse("q0 -> q1\nq1 -> a q1 | ε")
    assert ("q0", ("q1",)) in grammar.rules                    # et non ('q', '1')
    assert grammar.terminals == frozenset({"a"})


def test_variables_with_several_characters_need_spaces():
    grammar = Grammar.parse("S0 -> a S1 | ε\nS1 -> b S0")
    assert grammar.variables == frozenset({"S0", "S1"})


@pytest.mark.parametrize("text", [
    "", "S a", "S -> ", "S -> a |", "S -> a S | B", "S -> ε a", " -> a",
])
def test_syntax_errors(text):
    with pytest.raises(ValueError):
        Grammar.parse(text)


def test_validation_of_the_constructor():
    with pytest.raises(ValueError):
        Grammar(frozenset({"S"}), frozenset({"S"}), (), "S")                       # variable = terminal
    with pytest.raises(ValueError):
        Grammar(frozenset({"S"}), frozenset({"a"}), (), "T")                       # axiome inconnu
    with pytest.raises(ValueError):
        Grammar(frozenset({"S"}), frozenset({"a"}), (("S", ("b",)),), "S")        # symbole inconnu
    with pytest.raises(ValueError):
        Grammar(frozenset({"S"}), frozenset({"a"}), (("X", ("a",)),), "S")        # membre gauche inconnu


def test_grammar_is_immutable_and_hashable():
    grammar = Grammar.parse(ANBN)
    with pytest.raises(dataclasses.FrozenInstanceError):
        grammar.start = "T"
    assert len({grammar, Grammar.parse(ANBN)}) == 1


def test_duplicate_rules_are_removed():
    assert len(Grammar.parse("S -> a | a | a").rules) == 1


# --- classification ----------------------------------------------------------------------------------
def test_right_and_left_linear():
    right = Grammar.parse("S -> a S | b A\nA -> b A | ε")
    left = right.reversed()
    assert right.is_right_linear() and not right.is_left_linear() and right.is_regular()
    assert left.is_left_linear() and not left.is_right_linear() and left.is_regular()


def test_context_free_grammars_are_not_regular():
    for text in (ANBN, ANBN_EPSILON, AMBIGUOUS, EXPRESSIONS, PALINDROMES):
        assert not Grammar.parse(text).is_regular()


def test_rule_with_only_terminals_is_both_linear():
    grammar = Grammar.parse("S -> a b | ε")
    assert grammar.is_right_linear() and grammar.is_left_linear()


def test_reversed_generates_the_mirror_language():
    grammar = Grammar.parse("S -> a S | b A\nA -> b A | ε")           # a* b b*
    mirror = grammar.reversed()
    for word in words("ab", 5):
        assert mirror.derives(word[::-1]) == grammar.derives(word)


# --- 56. arbres de dérivation ------------------------------------------------------------------------------
@pytest.mark.parametrize("text, alphabet", [
    (ANBN, "ab"), (AMBIGUOUS, "a"), (EXPRESSIONS, "a+*()"), ("S -> a S | b", "ab"),
    ("S -> S a | b", "ab"),
])
def test_membership_agrees_with_an_independent_oracle(text, alphabet):
    grammar = Grammar.parse(text)
    length = 5
    expected = reference_language(grammar, length)
    for word in words(alphabet, length):
        assert grammar.derives(word) == (word in expected), word


def test_palindromes():
    grammar = Grammar.parse(PALINDROMES)
    for word in words("ab", 7):
        assert grammar.derives(word) == (word == word[::-1]), word


def test_membership_with_epsilon_rules():
    grammar = Grammar.parse(ANBN_EPSILON)
    for word in words("ab", 8):
        n = len(word) // 2
        assert grammar.derives(word) == (word == "a" * n + "b" * n)


@pytest.mark.parametrize("text, word", [
    (ANBN, "aabb"), (ANBN_EPSILON, "aabb"), (ANBN_EPSILON, ""), (AMBIGUOUS, "aaaa"),
    (EXPRESSIONS, "a+a*a"), (EXPRESSIONS, "(a+a)*a"), (PALINDROMES, "abbaabba"),
])
def test_parse_tree_is_valid_and_has_the_right_frontier(text, word):
    grammar = Grammar.parse(text)
    tree = grammar.parse_tree(word)
    assert tree is not None
    assert tree.word() == word
    assert grammar.is_valid_tree(tree)


def test_no_tree_for_a_word_outside_the_language():
    grammar = Grammar.parse(ANBN)
    assert grammar.parse_tree("aab") is None
    assert grammar.parse_tree("") is None and not grammar.derives("")


def test_tree_structure_for_a_n_b_n():
    tree = Grammar.parse(ANBN_EPSILON).parse_tree("aabb")
    assert tree.label == "S" and [c.label for c in tree.children] == ["a", "S", "b"]
    assert tree.depth() == 3 and tree.size() == 8


def test_epsilon_rule_gives_an_epsilon_leaf():
    tree = Grammar.parse(ANBN_EPSILON).parse_tree("")
    assert tree == ParseTree("S", (ParseTree("ε"),))
    assert tree.word() == ""


def test_left_recursive_grammar_respects_precedence():
    tree = Grammar.parse(EXPRESSIONS).parse_tree("a+a*a")
    assert [c.label for c in tree.children] == ["E", "+", "T"]        # le + est à la racine
    assert tree.children[2].word() == "a*a"                           # le * est plus profond


def test_parenthesised_expression():
    tree = Grammar.parse(EXPRESSIONS).parse_tree("(a+a)*a")
    top = tree.children[0]                                             # E -> T
    assert top.label == "T" and [c.label for c in top.children] == ["T", "*", "F"]


def test_unit_rule_cycles_do_not_loop():
    grammar = Grammar.parse("S -> S | a")
    tree = grammar.parse_tree("a")
    assert tree.depth() == 1                                           # S -> a, pas S -> S -> ...


def test_epsilon_and_unit_cycles():
    grammar = Grammar.parse("S -> A A | a\nA -> S | ε")
    for word in ("", "a", "aa", "aaa"):
        tree = grammar.parse_tree(word)
        assert tree is not None and tree.word() == word and grammar.is_valid_tree(tree)
    assert grammar.parse_tree("b") is None                              # lettre hors de la grammaire


def test_ambiguous_grammar_gives_one_valid_tree():
    grammar = Grammar.parse(AMBIGUOUS)
    tree = grammar.parse_tree("aaa")
    assert tree.word() == "aaa" and grammar.is_valid_tree(tree)


def test_is_valid_tree_rejects_wrong_trees():
    grammar = Grammar.parse(ANBN)
    assert not grammar.is_valid_tree(ParseTree("S", (ParseTree("b"),)))                       # règle inconnue
    assert not grammar.is_valid_tree(ParseTree("T", (ParseTree("a"), ParseTree("b"))))        # mauvaise racine


# --- dérivations gauche et droite ------------------------------------------------------------------------------
def test_leftmost_derivation_steps():
    tree = Grammar.parse(ANBN_EPSILON).parse_tree("aabb")
    assert tree.leftmost_derivation() == (
        ("S",), ("a", "S", "b"), ("a", "a", "S", "b", "b"), ("a", "a", "b", "b"),
    )
    assert tree.derivation_string() == "S ⇒ aSb ⇒ aaSbb ⇒ aabb"


def test_leftmost_and_rightmost_differ_on_a_branching_tree():
    tree = Grammar.parse(AMBIGUOUS).parse_tree("aa")                    # S -> S S, deux feuilles a
    assert tree.leftmost_derivation() == (("S",), ("S", "S"), ("a", "S"), ("a", "a"))
    assert tree.rightmost_derivation() == (("S",), ("S", "S"), ("S", "a"), ("a", "a"))
    assert tree.derivation_string(rightmost=True) == "S ⇒ SS ⇒ Sa ⇒ aa"


def test_derivation_of_the_empty_word():
    tree = Grammar.parse(ANBN_EPSILON).parse_tree("")
    assert tree.derivation_string() == "S ⇒ ε"


def test_every_derivation_ends_with_the_word():
    grammar = Grammar.parse(EXPRESSIONS)
    tree = grammar.parse_tree("a+a*a")
    for steps in (tree.leftmost_derivation(), tree.rightmost_derivation()):
        assert steps[0] == ("E",) and "".join(steps[-1]) == "a+a*a"
        assert all(symbol not in grammar.variables for symbol in steps[-1])


def test_each_step_applies_exactly_one_rule():
    grammar = Grammar.parse(EXPRESSIONS)
    steps = grammar.parse_tree("a+a*a").leftmost_derivation()
    assert len(steps) == len(grammar.parse_tree("a+a*a").rules()) + 1


def test_rules_in_preorder_are_the_leftmost_derivation():
    tree = Grammar.parse(ANBN_EPSILON).parse_tree("aabb")
    assert tree.rules() == (("S", ("a", "S", "b")), ("S", ("a", "S", "b")), ("S", ()))


@pytest.mark.parametrize("text, word", [
    (ANBN_EPSILON, "aabb"), (ANBN_EPSILON, ""), (EXPRESSIONS, "a+a*a"), (AMBIGUOUS, "aaaa"),
    (PALINDROMES, "abba"),
])
def test_tree_from_derivation_round_trip(text, word):
    """arbre -> suite de règles (dérivation gauche) -> arbre : on retrouve le même arbre."""
    grammar = Grammar.parse(text)
    tree = grammar.parse_tree(word)
    assert grammar.tree_from_leftmost_rules(tree.rules()) == tree


def test_tree_from_a_hand_written_derivation():
    grammar = Grammar.parse(ANBN)
    tree = grammar.tree_from_leftmost_rules([("S", ("a", "S", "b")), ("S", ("a", "b"))])
    assert tree.word() == "aabb" and grammar.is_valid_tree(tree)


def test_invalid_derivations_are_rejected():
    grammar = Grammar.parse(ANBN)
    with pytest.raises(ValueError):
        grammar.tree_from_leftmost_rules([("S", ("a", "S", "b"))])                  # incomplète
    with pytest.raises(ValueError):
        grammar.tree_from_leftmost_rules([("S", ("a", "b")), ("S", ("a", "b"))])    # trop longue
    with pytest.raises(ValueError):
        grammar.tree_from_leftmost_rules([("S", ("b",))])                           # règle inconnue
    with pytest.raises(ValueError):
        grammar.tree_from_leftmost_rules([("T", ("a", "b"))])                       # mauvaise variable


# --- affichage -------------------------------------------------------------------------------------------------------
def test_text_drawing():
    assert ParseTree("S", (ParseTree("a"),)).to_text() == "S\n└── a"
    tree = Grammar.parse(ANBN).parse_tree("ab")
    assert tree.to_text() == "S\n├── a\n└── b"


def test_dot_of_a_tree():
    tree = Grammar.parse(ANBN).parse_tree("ab")
    dot = tree.to_dot()
    assert dot.startswith("digraph tree {") and "ordering=out" in dot
    assert dot.count("->") == 2 and dot.count("shape=ellipse") == 1 and dot.count("shape=plaintext") == 2


def test_dot_escapes_quotes():
    assert 'label="\\""' in ParseTree('"').to_dot()


@needs_graphviz
def test_svg_of_a_tree():
    assert "<svg" in Grammar.parse(EXPRESSIONS).parse_tree("a+a").svg()


def test_save_a_tree(tmp_path):
    tree = Grammar.parse(ANBN).parse_tree("ab")
    tree.save(tmp_path / "arbre.dot")
    tree.save(tmp_path / "arbre.txt")
    assert (tmp_path / "arbre.dot").read_text(encoding="utf-8").startswith("digraph")
    assert (tmp_path / "arbre.txt").read_text(encoding="utf-8").startswith("S\n")
    with pytest.raises(ValueError):
        tree.save(tmp_path / "arbre.xyz")


def test_words_up_to():
    assert Grammar.parse(ANBN_EPSILON).words_up_to(4) == ("", "ab", "aabb")
