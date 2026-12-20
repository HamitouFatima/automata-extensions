# Exemples

Chaque exemple est un script autonome, commenté, qui affiche des résultats ; le résultat attendu de
chaque ligne est écrit en commentaire (`# ...`) à côté de l'instruction. Aucun chemin absolu : les
fichiers produits sont écrits dans `examples/output/` (créé automatiquement, ignoré par git).

**Prérequis** : avoir installé le projet depuis la racine (`python -m pip install -e ".[dev]"`).
Les commandes ci-dessous se lancent depuis la racine du projet (mais fonctionnent depuis n'importe quel dossier).

| Fichier | Thème | Commande |
|---|---|---|
| `01_analyse_dfa.py` | Analyse d'un DFA : accessibilité, émondage, complétion, minimisation, exécution | `python examples/01_analyse_dfa.py` |
| `02_analyse_nfa.py` | NFA avec ε : fermetures, déterminisation, miroir, complément, regex | `python examples/02_analyse_nfa.py` |
| `03_operations_langages.py` | Union, intersection, concaténation, étoile, miroir, **shuffle**, quotients, classe `Language` | `python examples/03_operations_langages.py` |
| `04_expressions_regulieres.py` | Dérivées de Brzozowski, Thompson, Glushkov, équivalence | `python examples/04_expressions_regulieres.py` |
| `05_grammaires.py` | Automate ↔ grammaire régulière, arbres de dérivation, forme de Chomsky, CYK | `python examples/05_grammaires.py` |
| `06_algebre.py` | Myhill-Nerode, automate résiduel, congruences, monoïde syntaxique, Arden | `python examples/06_algebre.py` |
| `07_visualisation.py` | Export DOT, SVG, PDF, PNG, TikZ | `python examples/07_visualisation.py` |
| `08_simulateur.py` | `run()` et page HTML `animate()` | `python examples/08_simulateur.py` |
| `demo_automate.py` | Démonstration historique de tous les lots d'algorithmes sur un DFA et un NFA | `python examples/demo_automate.py` |

Tout lancer d'un coup : `python examples/run_all.py`.

Le simulateur HTML est écrit dans `examples/output/simulateur.html` : ouvrez-le dans un navigateur
(double-clic), tapez un mot et utilisez *Suivant*, *Précédent* ou *Lecture automatique*.

Graphviz (programme `dot`) n'est nécessaire que pour les exports SVG/PDF/PNG de l'exemple 7 ;
sans lui, l'exemple le signale et continue.
