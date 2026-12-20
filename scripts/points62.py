"""Les 62 points du cahier des charges et leur implémentation (source unique de vérité).

* ``tests/test_cahier_des_charges.py`` vérifie que chaque cible existe vraiment ;
* ``python scripts/points62.py`` affiche le tableau en Markdown (utilisé dans README.md et FINAL.md).

Format d'une ligne : (numéro, fonctionnalité, cibles, fichier, fichier de tests).
Une cible s'écrit ``"module:Classe.méthode"`` (module relatif à ``automata_extensions``).
"""

A = "fa:ExtendedFA."          # algorithmes communs à DFA / NFA / GNFA
P = "fa/mixins/"

POINTS = [
    (1, "Parcours en profondeur DFS (itératif et récursif)", [A + "dfs_iterative", A + "dfs_recursive"], P + "analyse.py", "test_mixins_analyse.py"),
    (2, "Parcours en largeur BFS", [A + "bfs"], P + "analyse.py", "test_mixins_analyse.py"),
    (3, "États accessibles", [A + "accessible_states"], P + "analyse.py", "test_mixins_analyse.py"),
    (4, "Test d'accessibilité d'un état", [A + "is_accessible"], P + "analyse.py", "test_mixins_analyse.py"),
    (5, "États coaccessibles", [A + "coaccessible_states"], P + "analyse.py", "test_mixins_analyse.py"),
    (6, "Test de coaccessibilité d'un état", [A + "is_coaccessible"], P + "analyse.py", "test_mixins_analyse.py"),
    (7, "États utiles", [A + "useful_states"], P + "analyse.py", "test_mixins_analyse.py"),
    (8, "Trim (émondage)", [A + "trim"], P + "analyse.py", "test_mixins_analyse.py, test_conversions_to.py"),
    (9, "Test automate émondé", [A + "is_trim"], P + "analyse.py", "test_mixins_analyse.py"),
    (10, "Composantes fortement connexes (Tarjan)", [A + "strongly_connected_components"], P + "analyse.py", "test_mixins_analyse.py"),
    (11, "Existence d'un cycle", [A + "has_cycle"], P + "analyse.py", "test_mixins_analyse.py"),
    (12, "Existence d'un cycle depuis un état", [A + "has_cycle_from"], P + "analyse.py", "test_mixins_analyse.py"),
    (13, "Langage vide", [A + "is_empty"], P + "analyse.py", "test_mixins_analyse.py"),
    (14, "Langage infini / fini", [A + "is_infinite", A + "is_finite"], P + "analyse.py", "test_mixins_analyse.py"),
    (15, "Reconnaissance d'un mot", [A + "accepts"], P + "analyse.py", "test_dfa_algorithms.py, test_simulation.py"),
    (16, "Trace / exécution détaillée d'un mot", [A + "trace", A + "run"], P + "analyse.py, " + P + "simulation.py", "test_mixins_analyse.py, test_simulation.py"),
    (17, "États atteignables depuis un état", [A + "reachable_from"], P + "analyse.py", "test_mixins_analyse.py"),
    (18, "Prédécesseurs / ancêtres", [A + "direct_predecessors", A + "ancestors"], P + "analyse.py", "test_mixins_analyse.py"),
    (19, "Sous-automate induit", [A + "induced_subautomaton"], P + "analyse.py", "test_mixins_analyse.py, test_conversions_to.py"),
    (20, "Test automate complet", [A + "is_complete"], P + "analyse.py", "test_mixins_analyse.py"),
    (21, "Complétion", [A + "complete"], P + "conversions.py", "test_determinisation.py"),
    (22, "Complément", ["fa:ExtendedDFA.complement", "fa:ExtendedNFA.complement"], "fa/dfa.py, fa/nfa.py", "test_determinisation.py, test_conversions_to.py"),
    (23, "Produit cartésien paresseux", [A + "product"], P + "relations.py", "test_relations.py"),
    (24, "Inclusion de langages", [A + "language_subset", A + "inclusion_counterexample"], P + "relations.py", "test_relations.py"),
    (25, "Égalité de langages", [A + "language_equals", A + "distinguishing_word"], P + "relations.py", "test_relations.py"),
    (26, "Isomorphisme", [A + "is_isomorphic"], P + "relations.py", "test_relations.py"),
    (27, "Langage préfixe clos", [A + "is_prefix_closed"], P + "minimisation.py", "test_minimisation.py"),
    (28, "Plus grand sous-langage préfixe clos", [A + "largest_prefix_closed_sublanguage"], P + "minimisation.py", "test_minimisation.py"),
    (29, "États distinguables", [A + "distinguishable_pairs"], P + "minimisation.py", "test_minimisation.py"),
    (30, "Classes d'équivalence de Myhill-Nerode (états)", [A + "nerode_classes"], P + "minimisation.py", "test_minimisation.py"),
    (31, "Test automate minimal", [A + "is_minimal"], P + "minimisation.py", "test_minimisation.py"),
    (32, "Minimisation", [A + "minimize"], P + "minimisation.py", "test_minimisation.py"),
    (33, "Test automate déterministe", [A + "is_deterministic"], P + "analyse.py", "test_mixins_analyse.py"),
    (34, "ε-fermeture", [A + "epsilon_closure", A + "epsilon_closure_of_set"], P + "analyse.py", "test_mixins_analyse.py"),
    (35, "Déterminisation", [A + "determinize", "fa:ExtendedNFA._build_determinized"], P + "conversions.py, fa/nfa.py", "test_determinisation.py"),
    (36, "Reverse (miroir)", [A + "reverse"], P + "conversions.py", "test_determinisation.py"),
    (37, "Suppression des transitions ε", [A + "remove_epsilon_transitions"], P + "conversions.py", "test_determinisation.py"),
    (38, "Langage universel", [A + "is_universal"], P + "relations.py", "test_relations.py"),
    (39, "Élimination des états", [A + "state_elimination_steps", A + "to_regex_by_elimination"], P + "conversions.py", "test_elimination.py"),
    (40, "Export DOT", [A + "dot"], P + "visualisation.py", "test_visualisation.py"),
    (41, "Export SVG / PDF / PNG / TikZ", [A + "svg", A + "pdf", A + "png", A + "tikz", A + "save"], P + "visualisation.py", "test_visualisation.py, test_visualisation_extra.py"),
    (42, "Union", [A + "language_union"], P + "operations.py", "test_operations.py"),
    (43, "Intersection", [A + "language_intersection"], P + "operations.py", "test_operations.py"),
    (44, "Différence", [A + "language_difference"], P + "operations.py", "test_operations.py"),
    (45, "Concaténation", [A + "language_concatenation"], P + "operations.py", "test_operations.py"),
    (46, "Étoile de Kleene", [A + "language_star"], P + "operations.py", "test_operations.py"),
    (47, "Quotient à gauche", [A + "left_quotient_by_word", A + "language_left_quotient"], P + "operations.py", "test_operations.py, test_operations_extra.py"),
    (48, "Quotient à droite", [A + "right_quotient_by_word", A + "language_right_quotient"], P + "operations.py", "test_operations.py, test_operations_extra.py"),
    (49, "Dérivées de Brzozowski", ["regex:Regex.derivative", "regex:Regex.derivative_by_word"], "regex/regex.py", "test_regex.py"),
    (50, "Automate de Brzozowski (double miroir)", [A + "brzozowski_minimize"], P + "minimisation.py", "test_minimisation.py"),
    (51, "Regex -> NFA (Thompson)", ["regex:Regex.to_nfa"], "regex/regex.py", "test_regex.py"),
    (52, "NFA -> DFA (sous-ensembles)", ["fa:ExtendedNFA.determinize", A + "to_dfa"], P + "conversions.py", "test_determinisation.py"),
    (53, "DFA -> regex par élimination des états", [A + "to_regex_by_elimination"], P + "conversions.py", "test_elimination.py"),
    (54, "DFA -> regex par système d'équations (Arden)", [A + "to_regex_by_equations", A + "equation_system"], P + "conversions.py", "test_equations.py"),
    (55, "Automate <-> grammaire régulière", [A + "to_right_grammar", A + "to_left_grammar", "grammar:Grammar.to_nfa"], P + "grammaire.py, grammar/grammar.py", "test_grammar_automata.py"),
    (56, "Arbres de dérivation", ["grammar:Grammar.parse_tree", "grammar:Grammar.is_valid_tree", "grammar:ParseTree.leftmost_derivation", "grammar:ParseTree.rightmost_derivation", "grammar:Grammar.leftmost_derivation"], "grammar/grammar.py, grammar/tree.py", "test_grammar.py, test_grammar_transformations.py"),
    (57, "Lemme d'Arden", ["regex:arden"], "regex/equations.py", "test_equations.py"),
    (58, "Systèmes d'équations rationnelles", ["regex:solve_system", A + "equation_system"], "regex/equations.py", "test_equations.py"),
    (59, "Classes de Myhill-Nerode du langage (quotients)", [A + "myhill_nerode_classes", A + "nerode_index"], P + "algebra.py", "test_algebra.py"),
    (60, "Automate résiduel", [A + "residual_automaton"], P + "algebra.py", "test_algebra.py"),
    (61, "Morphismes d'automates, quotients par congruence", [A + "is_morphism", A + "find_morphism", A + "quotient_by", A + "is_congruence"], P + "algebra.py", "test_algebra.py"),
    (62, "Monoïde syntaxique", [A + "syntactic_monoid", "algebra:SyntacticMonoid"], P + "algebra.py, algebra/monoid.py", "test_algebra.py"),
]

# Fonctionnalités des sections 1 et 2.5 du cahier des charges (hors des 62 points).
EXTRAS = [
    ("Opération shuffle (mélange)", ["fa:ExtendedFA.language_shuffle", "language:Language.shuffle"], P + "operations.py", "test_operations_extra.py"),
    ("run() : exécution détaillée", ["fa:ExtendedFA.run"], P + "simulation.py", "test_simulation.py"),
    ("animate() : simulateur HTML", ["fa:ExtendedFA.animate"], P + "simulation.py, fa/_html.py", "test_simulation.py"),
    ("Interface Language", ["language:Language.accepts", "language:Language.to_dfa", "language:Language.to_regex", "language:Language.to_cfg"], "language.py", "test_language.py"),
    ("Regex : nullable, firstpos, followpos, simplify, to_dfa", ["regex:Regex.nullable", "regex:Regex.firstpos", "regex:Regex.followpos", "regex:Regex.simplify", "regex:Regex.to_dfa"], "regex/regex.py", "test_regex.py, test_regex_positions.py"),
    ("Grammaires algébriques : CNF, CYK, nettoyage", ["grammar:Grammar.to_chomsky_normal_form", "grammar:Grammar.cyk", "grammar:Grammar.remove_useless_symbols"], "grammar/transformations.py", "test_grammar_transformations.py"),
    ("Conversions to_dfa / to_nfa / to_gnfa / to_regex / to_grammar", [A + "to_dfa", A + "to_nfa", A + "to_gnfa", A + "to_regex", A + "to_grammar"], "fa/mixins/conversions.py", "test_conversions_to.py"),
    ("Contre-exemple d'équivalence", [A + "distinguishing_word"], P + "relations.py", "test_relations.py"),
]


def table(rows=None) -> str:
    """Le tableau des 62 points en Markdown."""
    lines = ["| N° | Fonctionnalité | Implémentation | Fichier | Tests | État |", "|---|---|---|---|---|---|"]
    for number, title, targets, location, tests in POINTS:
        names = ", ".join(f"`{t.split(':', 1)[1]}`" for t in targets)
        lines.append(f"| {number} | {title} | {names} | `{location}` | `{tests}` | Complet |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(table())
