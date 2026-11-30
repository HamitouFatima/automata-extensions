# automata-extensions

Extension **pédagogique** de la bibliothèque [`automata-lib`](https://pypi.org/project/automata-lib/)
(version figée **9.2.0**), sans jamais modifier cette dernière. Projet L2 Informatique 2026.

## 1. Idée générale

`automata-lib` fournit `DFA`, `NFA`, `GNFA` mais il lui manque de nombreux algorithmes
classiques (états accessibles, émondage, complément, équivalence, grammaires...).
On les ajoute par **héritage multiple + mixins** :

```
ExtendedFA = AnalyseMixin + ConversionMixin + GrammaireMixin + VisualisationMixin + FA
ExtendedDFA  = ExtendedFA + DFA
ExtendedNFA  = ExtendedFA + NFA
ExtendedGNFA = ExtendedFA + GNFA
```

Les algorithmes qui ne dépendent que du graphe de l'automate (états, transitions) sont écrits
**une seule fois** dans `ExtendedFA` et fonctionnent donc pour les trois types d'automates.
Seule la *construction* d'un nouvel automate est spécialisée (`ExtendedDFA`, `ExtendedNFA`).

## 2. Installation

```
python -m pip install pytest
python -m pip install -e .
python -m pytest
```

## 3. Conventions

| Règle | Exemple |
|---|---|
| Aucune méthode ne modifie `self` ; une transformation renvoie un **nouvel** automate | `dfa2 = dfa.trim()` |
| Les méthodes sont composables | `dfa.trim().minimize()` |
| Calculs : nom classique | `accessible_states()` |
| Prédicats : `is_...` | `is_trim()`, `is_accessible(q)` |
| Algorithmes lisibles, proches des livres, sans optimisation prématurée | BFS clair |
| Chaque méthode a une docstring avec sa **complexité** | voir le code |
| Ordre des parcours déterministe (successeurs triés par `repr`) | résultats reproductibles |

## 4. Lot 1 — Parcours, accessibilité, émondage

Fichier : `automata_extensions/fa/mixins/analyse.py`

| N° sujet | Méthode | Principe | Complexité |
|---|---|---|---|
| 1 | `dfs_iterative(start)`, `dfs_recursive(start)` | Parcours en profondeur avec pile / avec récursion (même ordre) | O(\|Q\|+\|E\|) |
| 2 | `bfs(start)` | Parcours en largeur avec file | O(\|Q\|+\|E\|) |
| 3 | `accessible_states()` | BFS depuis l'état initial | O(\|Q\|+\|E\|) |
| 4 | `is_accessible(q)` | `q` ∈ états accessibles | O(\|Q\|+\|E\|) |
| 5 | `coaccessible_states()` | BFS sur le graphe **renversé** depuis les états finaux | O(\|Q\|+\|E\|) |
| 6 | `is_coaccessible(q)` | `q` ∈ états coaccessibles | O(\|Q\|+\|E\|) |
| 7 | `useful_states()` | accessibles ∩ coaccessibles | O(\|Q\|+\|E\|) |
| 8 | `trim()` | sous-automate induit par les états utiles | O(\|Q\|+\|E\|) |
| 9 | `is_trim()` | tous les états sont utiles | O(\|Q\|+\|E\|) |
| 17 | `reachable_from(q)` | BFS depuis `q` | O(\|Q\|+\|E\|) |
| 19 | `induced_subautomaton(S)` | restriction aux états de `S` | O(\|Q\|+\|E\|) |

> Remarque : l'implémentation trie les successeurs pour un ordre reproductible, ce qui ajoute
> un facteur log : O(\|Q\| + \|E\| log \|E\|). Sans tri, on retrouve la complexité théorique.

### Rappels théoriques

* **Accessible** : atteignable depuis l'état initial.
* **Coaccessible** : depuis cet état on peut atteindre un état final.
* **Utile** = accessible **et** coaccessible. **Émonder** = supprimer les états non utiles ;
  le langage reconnu ne change pas.

### Exemple

```
        a            a            a
 → (q0) ───▶ (q1) ───▶ ((q2)) ◀──┐ (boucle a)
    │ b                    ▲  └───┘
    ▼                      │ a
   (q4) ⟲ a               (q3)   ← inaccessible
   (puits : accessible, mais non coaccessible)
```

```python
from automata_extensions.fa import ExtendedDFA

dfa = ExtendedDFA(
    states={"q0", "q1", "q2", "q3", "q4"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q4"}, "q1": {"a": "q2"}, "q2": {"a": "q2"},
        "q3": {"a": "q2"}, "q4": {"a": "q4"},
    },
    initial_state="q0",
    final_states={"q2"},
    allow_partial=True,          # transitions incomplètes autorisées
)

dfa.bfs()                  # ('q0', 'q1', 'q4', 'q2')
dfa.accessible_states()    # {q0, q1, q2, q4}
dfa.coaccessible_states()  # {q0, q1, q2, q3}
dfa.useful_states()        # {q0, q1, q2}
dfa.trim()                 # nouvel automate à 3 états (dfa est inchangé)
```

### Décisions de conception

* **Une seule source de vérité** : tout est calculé à partir de `iter_transitions()` de
  `automata-lib`, donc les ε-transitions d'un NFA comptent comme des arêtes.
* **`trim()` garde toujours l'état initial**, sinon l'automate ne serait plus valide. Pour un
  langage vide, `trim()` renvoie donc un seul état non final, et `is_trim()` y reste `False`.
* **`_build_induced`** est le seul point spécialisé par type d'automate (DFA : transitions
  filtrées avec `allow_partial=True` ; NFA : ε-transitions conservées).
* Les mixins n'ont ni `__init__` ni état (`__slots__ = ()`).

### Limites connues (lot 1)

* `trim()` n'est pas encore disponible sur `ExtendedGNFA` (les analyses en lecture seule le sont).
* Aucun cache : chaque appel reconstruit les listes d'adjacence.
* `dfs_recursive` est limité par la profondeur de récursion de Python (~1000 états).

## 5. Tests

`python -m pytest -v` : cas nominal, état inaccessible, état puits, langage vide,
NFA avec ε-transition, erreurs (état inconnu), immuabilité de l'automate d'origine.
## 6. Fonctionnalités prévues — Lot 2

Les fonctionnalités suivantes sont prévues pour les prochaines étapes du projet :

- Détection des cycles et calcul des composantes fortement connexes (Tarjan).
- Détection du langage vide et du langage infini.
- Calcul des prédécesseurs et des ancêtres.
- Vérification de la complétude et complétion des automates.
- Complémentation des DFA.
- Traçage de l'exécution d'un mot (`trace`).
- Ajout d'un wrapper `accepts(mot)`.

Ces fonctionnalités seront documentées et testées au fur et à mesure de leur implémentation.

