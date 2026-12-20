"""Exemple 5 — Grammaires : automate <-> grammaire régulière, arbres de dérivation, forme de Chomsky, CYK.

Lancer :  python examples/05_grammaires.py
"""

from _common import OUTPUT, show
from automata_extensions import ExtendedDFA, Grammar

# Automate -> grammaire régulière : mots sur {a,b} contenant un nombre pair de a.
dfa = ExtendedDFA(
    states={"P", "I"}, input_symbols={"a", "b"},
    transitions={"P": {"a": "I", "b": "P"}, "I": {"a": "P", "b": "I"}},
    initial_state="P", final_states={"P"},
)
right = dfa.to_right_grammar()
print(right)                      # P -> a I | b P | ε   puis   I -> b I | a P
show("grammaire linéaire à gauche ?", dfa.to_left_grammar().is_left_linear())   # True

# Grammaire -> automate (retour) : le langage est le même.
back = right.to_nfa({"a", "b"})
show("grammaire -> NFA équivalent au DFA", back.language_equals(dfa))            # True

# Grammaire hors-contexte : a^n b^n, avec arbre de dérivation.
g = Grammar.parse("S -> a S b | ε")
tree = g.parse_tree("aabb")
print(tree.to_text())
print(tree.derivation_string())                  # S ⇒ aSb ⇒ aaSbb ⇒ aabb
print(tree.derivation_string(rightmost=True))
show("arbre valide ?", g.is_valid_tree(tree))    # True
tree.save(OUTPUT / "arbre_aabb.dot")             # .svg / .png / .pdf possibles avec Graphviz

# Nettoyage, forme normale de Chomsky, CYK.
cnf = g.to_chomsky_normal_form()
print(cnf)
show("en forme de Chomsky ?", cnf.is_chomsky_normal_form())     # True
show("cyk('aabb') / cyk('aab')", (g.cyk("aabb"), g.cyk("aab")))   # (True, False)
