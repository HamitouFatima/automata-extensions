"""Démonstration : on crée un automate et on teste les méthodes des lots 1 à 8.

Lancer depuis le dossier du projet :   python examples/demo_automate.py
Modifie l'automate ci-dessous (ÉTAPE 1) pour essayer le tien.
"""

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.regex import parse


def fmt(x):
    """Affiche proprement ensembles, tuples et états (triés)."""
    if isinstance(x, (set, frozenset)):
        return "{" + ", ".join(sorted(fmt(i) for i in x)) + "}"
    if isinstance(x, tuple):
        return "(" + ", ".join(fmt(i) for i in x) + ")"
    return str(x)


def show(title, value):
    print(f"{title:<42} {fmt(value)}")


# ---------------------------------------------------------------------------
# ÉTAPE 1 : ton automate (DFA). Ici : q3 est inaccessible, q4 est un état mort.
# allow_partial=True autorise des transitions manquantes.
# ---------------------------------------------------------------------------
dfa = ExtendedDFA(
    states={"q0", "q1", "q2", "q3", "q4"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q4"},
        "q1": {"a": "q2"},
        "q2": {"a": "q2"},
        "q3": {"a": "q2"},
        "q4": {"a": "q4"},
    },
    initial_state="q0",
    final_states={"q2"},
    allow_partial=True,
)

print("=== LOT 1 : parcours, accessibilité, émondage ===")
show("bfs()", dfa.bfs())
show("dfs_iterative()", dfa.dfs_iterative())
show("accessible_states()", dfa.accessible_states())
show("coaccessible_states()", dfa.coaccessible_states())
show("useful_states()", dfa.useful_states())
show("is_trim()", dfa.is_trim())
trimmed = dfa.trim()
show("trim().states", trimmed.states)
show("trim().is_trim()", trimmed.is_trim())

print("\n=== LOT 2 : cycles, vide/infini, complétion, trace ===")
show("strongly_connected_components()", dfa.strongly_connected_components())
show("has_cycle()", dfa.has_cycle())
show("is_empty()", dfa.is_empty())
show("is_infinite()", dfa.is_infinite())
show("is_complete()", dfa.is_complete())
show("complete().states", dfa.complete().states)
show("complement().accepts_input('b')", dfa.complement().accepts_input("b"))
for mot in ("aa", "aaa", "ab", ""):
    show(f"accepts({mot!r})", dfa.accepts(mot))
show("trace('aaa')", dfa.trace("aaa"))
show("trace('ab')  (bloqué)", dfa.trace("ab"))
show("direct_predecessors('q2')", dfa.direct_predecessors("q2"))

print("\n=== LOT 3 : NFA, ε-fermeture, déterminisation, miroir ===")
nfa = ExtendedNFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"": {"q1"}, "a": {"q0"}},   # "" = transition epsilon
        "q1": {"b": {"q1", "q2"}},
        "q2": {},
    },
    initial_state="q0",
    final_states={"q2"},
)
show("nfa.is_deterministic()", nfa.is_deterministic())
show("nfa.epsilon_closure('q0')", nfa.epsilon_closure("q0"))
det = nfa.determinize()
show("nfa.determinize().states", det.states)
show("nfa.remove_epsilon_transitions() sans ε", all(s != "" for _, _, s in nfa.remove_epsilon_transitions()._edges()))
show("nfa.reverse().accepts('bba')", nfa.reverse().accepts_input("bba"))

print("\n=== LOT 4 : relations entre automates ===")
show("dfa.language_equals(dfa.minimize())", dfa.language_equals(dfa.minimize()))
show("dfa.language_subset(nfa)  (alphabet identique)", dfa.language_subset(nfa))
show("dfa.distinguishing_word(nfa)", dfa.distinguishing_word(nfa))
show("dfa.is_isomorphic(dfa.trim())", dfa.is_isomorphic(dfa.trim()))
show("dfa.is_universal()", dfa.is_universal())
show("shortest_word()", dfa.shortest_word())

print("\n=== LOT 5 : minimisation ===")
show("dfa.is_minimal()", dfa.is_minimal())
show("dfa.nerode_classes()", dfa.nerode_classes())
show("dfa.distinguishable_pairs()", dfa.distinguishable_pairs())
minimal = dfa.minimize()
show("dfa.minimize().states", minimal.states)
show("dfa.minimize().is_minimal()", minimal.is_minimal())
show("nfa.minimize() : nombre d'états", len(nfa.minimize().states))

print("\n=== LOT 6 : expression régulière et exports ===")
show("dfa.to_regex_by_elimination()", dfa.to_regex_by_elimination())
show("nfa.to_regex_by_elimination()", nfa.to_regex_by_elimination())
show("étapes d'élimination (états retirés)", tuple(s for s, _ in dfa.state_elimination_steps()))
print()
print(dfa.trim().dot())
print(dfa.trim().tikz())

# Écrit les fichiers dans le dossier courant. SVG/PDF demandent Graphviz.
dfa.trim().save("demo_automate.dot")
dfa.trim().save("demo_automate.tex")
try:
    dfa.trim().save("demo_automate.svg")
    dfa.trim().save("demo_automate.pdf")
    print("Fichiers écrits : demo_automate.dot / .tex / .svg / .pdf")
except RuntimeError as erreur:
    print("SVG/PDF non générés (Graphviz) :", str(erreur)[:80])

print("\n=== LOT 7 : opérations sur les langages ===")
autre = ExtendedDFA(                      # mots de {a, b} qui se terminent par a
    states={"s0", "s1"},
    input_symbols={"a", "b"},
    transitions={"s0": {"a": "s1", "b": "s0"}, "s1": {"a": "s1", "b": "s0"}},
    initial_state="s0",
    final_states={"s1"},
)
union = dfa.language_union(autre)
inter = dfa.language_intersection(autre)
diff = dfa.language_difference(autre)
concat = dfa.language_concatenation(autre)
etoile = dfa.language_star()
for mot in ("aa", "aba", "aaa", "b", ""):
    print(f"mot {mot!r:6}  dfa={dfa.accepts(mot)!s:5} autre={autre.accepts(mot)!s:5}"
          f"  union={union.accepts(mot)!s:5} inter={inter.accepts(mot)!s:5}"
          f" diff={diff.accepts(mot)!s:5} etoile={etoile.accepts(mot)!s:5}")
show("concaténation accepte 'aaab' ?", concat.accepts("aaab"))
show("concaténation accepte 'aaaa' ?", concat.accepts("aaaa"))
show("quotient à gauche par 'a' accepte 'a' ?", dfa.left_quotient_by_word("a").accepts("a"))
show("quotient à droite par 'a' accepte 'aa' ?", dfa.right_quotient_by_word("a").accepts("a"))
show("brzozowski == minimize (isomorphes) ?", dfa.brzozowski_minimize().is_isomorphic(dfa.minimize()))

print("\n=== LOT 8 : expressions régulières ===")
regex = parse("(a|b)*abb")
show("regex", regex)
show("dérivée par a", regex.derivative("a"))
show("dérivée par le mot 'ab'", regex.derivative_by_word("ab"))
show("matches('aabb') / matches('ab')", (regex.matches("aabb"), regex.matches("ab")))
show("Thompson : nombre d'états", len(regex.to_nfa().states))
automate_des_derivees = regex.to_dfa()
show("DFA des dérivées : états", tuple(sorted(str(e) for e in automate_des_derivees.states)))
show("(a|b)* equivalent a (a*b*)* ?", parse("(a|b)*").equivalent(parse("(a*b*)*")))
print()
for equation in dfa.equation_system():
    print("  ", equation)
show("regex par équations (Arden)", dfa.to_regex_by_equations())
show("regex par élimination (lot 6)", dfa.to_regex_by_elimination())
show("les deux sont équivalentes ?", parse(dfa.to_regex_by_equations()).equivalent(parse(dfa.to_regex_by_elimination())))
