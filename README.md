## 🎥 Vidéo de présentation

Une démonstration vidéo du projet présente les fonctionnalités développées, leur utilisation ainsi que plusieurs exemples d'exécution.

▶️ **Voir la vidéo de présentation :** [HAMITOU_Fatima_Zahra – Présentation du projet]
(https://youtu.be/w7Be8wBKAjA)
# automata-extensions

Extension **pédagogique** de la bibliothèque [`automata-lib`](https://pypi.org/project/automata-lib/) (version utilisée : **9.2.0**), sans jamais modifier directement cette dernière.

Projet réalisé dans le cadre de ma deuxième année de Licence Mathématiques et Informatique (L2 MIN) à l’Université Grenoble Alpes (UGA), en 2026.

## 1. Présentation du projet

`automata-lib` fournit des classes permettant de manipuler des automates finis déterministes (`DFA`), non déterministes (`NFA`) et généralisés (`GNFA`). Cependant, plusieurs algorithmes classiques de la théorie des automates ne sont pas directement disponibles.

Ce projet vise à enrichir cette bibliothèque en ajoutant des fonctionnalités d'analyse, de transformation, de comparaison, de minimisation, de manipulation des langages et de traitement des expressions régulières.

### Architecture

L'extension repose sur l'héritage multiple et l'utilisation de mixins :
```markdown
```python
from automata_extensions.fa import ExtendedFA, ExtendedDFA, ExtendedNFA, ExtendedGNFA
```

Les algorithmes qui dépendent uniquement du graphe de l'automate (états et transitions) sont implémentés une seule fois dans `ExtendedFA`. Ils sont ainsi réutilisables pour les différents types d'automates.

Seule la construction de nouveaux automates est spécialisée dans les classes correspondantes (`ExtendedDFA`, `ExtendedNFA`).

## 2. Installation

### 2.1 Prérequis

- Python 3.13
- pip
- Graphviz
- `automata-lib` 9.2.0

### 2.2 Installation sous Windows

**Installer Graphviz :**

```powershell
winget install Graphviz.Graphviz
```

**Ajouter Graphviz au PATH :**

Si Graphviz n'est pas déjà accessible depuis le terminal, ajouter son dossier `bin` au PATH :

```text
C:\Program Files\Graphviz\bin
```

Fermer puis rouvrir le terminal après la modification.

**Installer les dépendances Python :**

À la racine du projet, exécuter :

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

**Installer le projet :**

```powershell
python -m pip install -e .
```

### 2.3 Vérification de l'installation

Vérifier Graphviz :

```powershell
dot -V
```

Vérifier Matplotlib :

```powershell
python -c "import matplotlib.pyplot as plt; print('Matplotlib OK')"
```

Lancer les tests :

```powershell
python -m pytest
```

## 3. Conventions de conception

| Règle | Exemple |
|---|---|
| Aucune méthode ne modifie `self` ; une transformation renvoie un nouvel automate | `dfa2 = dfa.trim()` |
| Les méthodes sont composables | `dfa.trim().minimize()` |
| Les calculs utilisent des noms classiques | `accessible_states()` |
| Les prédicats commencent par `is_` | `is_trim()`, `is_accessible(q)` |
| Les algorithmes restent lisibles et proches des cours | BFS clair |
| Chaque méthode possède une docstring indiquant sa complexité | Voir le code |
|Les parcours sont déterministes : successeurs triés selon `canon_repr` | Résultats reproductibles |

---

## 4. Analyse et parcours des automates

Fichier principal : `automata_extensions/fa/mixins/analyse.py`

Cette partie regroupe les algorithmes permettant d'explorer le graphe d'un automate et d'étudier les propriétés de ses états.

### 4.1 Parcours en profondeur et en largeur

| Méthode | Principe | Complexité |
|---|---|---|
| `dfs_iterative(start)` | Parcours en profondeur avec une pile | O(\|Q\|+\|E\|) |
| `dfs_recursive(start)` | Parcours en profondeur récursif | O(\|Q\|+\|E\|) |
| `bfs(start)` | Parcours en largeur avec une file | O(\|Q\|+\|E\|) |
| `reachable_from(q)` | États accessibles depuis un état donné | O(\|Q\|+\|E\|) |

### 4.2 Accessibilité et coaccessibilité

| Méthode | Principe | Complexité |
|---|---|---|
| `accessible_states()` | BFS depuis l'état initial | O(\|Q\|+\|E\|) |
| `is_accessible(q)` | Vérifie si `q` est accessible depuis l'état initial | O(\|Q\|+\|E\|) |
| `coaccessible_states()` | BFS sur le graphe renversé depuis les états finaux | O(\|Q\|+\|E\|) |
| `is_coaccessible(q)` | Vérifie si `q` est coaccessible | O(\|Q\|+\|E\|) |
| `useful_states()` | Intersection des états accessibles et coaccessibles | O(\|Q\|+\|E\|) |
| `induced_subautomaton(S)` | Restriction de l'automate aux états de `S` | O(\|Q\|+\|E\|) |
| `trim()` | Construction du sous-automate induit par les états utiles | O(\|Q\|+\|E\|) |
| `is_trim()` | Vérifie si tous les états sont utiles | O(\|Q\|+\|E\|) |

**Rappels théoriques :**

- Un état est **accessible** s'il est atteignable depuis l'état initial.
- Un état est **coaccessible** s'il permet d'atteindre un état final.
- Un état est **utile** s'il est à la fois accessible et coaccessible.
- Un automate est **émondé** lorsque tous ses états sont utiles.

Émonder un automate consiste à supprimer les états non utiles sans modifier le langage reconnu.

### 4.3 Exemple

```python
from automata_extensions.fa import ExtendedDFA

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

dfa.bfs()                  # ('q0', 'q1', 'q4', 'q2')
dfa.accessible_states()    # {q0, q1, q2, q4}
dfa.coaccessible_states()  # {q0, q1, q2, q3}
dfa.useful_states()        # {q0, q1, q2}
dfa.trim()                 # nouvel automate à 3 états
```

### 4.4 Décisions de conception et limites

- Les calculs sont réalisés à partir de `iter_transitions()` de `automata-lib`. Les ε-transitions d'un NFA sont donc prises en compte comme des arêtes.
- `trim()` conserve toujours l'état initial afin de garantir la validité de l'automate. Pour un langage vide, il renvoie un seul état non final.
- `_build_induced` est le seul point spécialisé selon le type d'automate : transitions filtrées avec `allow_partial=True` pour un DFA et conservation des ε-transitions pour un NFA.
- Les mixins ne possèdent ni `__init__` ni état propre (`__slots__ = ()`).
- Aucun cache n'est utilisé : chaque appel reconstruit les listes d'adjacence.
- `dfs_recursive` est limité par la profondeur de récursion de Python (environ 1000 états).
- `trim()` n'est pas disponible sur `ExtendedGNFA` ; les analyses en lecture seule le sont.

Remarque sur les complexités : le tri des successeurs pour garantir un ordre reproductible ajoute un facteur logarithmique. Sans tri, on retrouve les complexités théoriques indiquées dans les tableaux.

---

## 5. Propriétés des automates

Cette partie regroupe les algorithmes qui permettent d'étudier les cycles, le langage reconnu, les prédécesseurs et la complétude d'un automate.

Fichiers principaux : `mixins/analyse.py`, `mixins/conversions.py` et `fa/dfa.py`.

### 5.1 Cycles et composantes fortement connexes

| Méthode | Principe | Complexité |
|---|---|---|
| `strongly_connected_components()` | Algorithme de Tarjan : un seul DFS, numéros `index` et `low`, pile ; `low == index` indique une racine de composante | O(\|Q\|+\|E\|) |
| `has_cycle()` | DFS à trois couleurs : une arête vers un état en cours de traitement indique un cycle | O(\|Q\|+\|E\|) |
| `has_cycle_from(q)` | Même DFS, limité aux états accessibles depuis `q` | O(\|Q\|+\|E\|) |

Deux états appartiennent à la même composante fortement connexe si chacun peut atteindre l'autre. Les composantes partitionnent l'ensemble des états ; un état isolé constitue une composante à lui seul.

### 5.2 Langage vide et langage infini

| Méthode | Principe | Complexité |
|---|---|---|
| `is_empty()` | Vérifie qu'aucun état accessible n'est final | O(\|Q\|+\|E\|) |
| `is_infinite()` | Recherche un cycle utile contenant au moins une transition qui lit une lettre | O(\|Q\|+\|E\|) |
| `is_finite()` | Négation de `is_infinite()` | O(\|Q\|+\|E\|) |
| `accepts(mot)` | Enveloppe de `accepts_input` fourni par `automata-lib` | O(\|mot\|) |
| `trace(mot)` | Renvoie les états ou ensembles d'états rencontrés pendant la lecture du mot | O(\|mot\|) |

**Pourquoi `is_infinite()` est subtil :**

Un cycle ne suffit pas pour conclure qu'un langage est infini. Il faut que :

1. Le cycle soit utile, c'est-à-dire accessible depuis l'état initial et permettant d'atteindre un état final.
2. Il contienne au moins une transition qui lit une lettre. Un cycle composé uniquement de ε-transitions ne permet pas de produire une infinité de mots différents.

Le fixture `nfa_eps_cycle` permet de tester ce cas particulier.

### 5.3 Prédécesseurs et complétude

| Méthode | Principe | Complexité |
|---|---|---|
| `direct_predecessors(q)` | Prédécesseurs directs d'un état | O(\|Q\|+\|E\|) |
| `ancestors(q)` | Tous les états qui peuvent atteindre `q`, par BFS sur le graphe renversé | O(\|Q\|+\|E\|) |
| `is_complete()` | Vérifie que chaque état possède une transition pour chaque symbole | O(\|Q\|·\|Σ\|+\|E\|) |
| `complete()` | Ajoute un état puits qui absorbe les transitions manquantes | O(\|Q\|·\|Σ\|+\|E\|) |

### 5.4 Complément d'un DFA

| Méthode | Principe | Complexité |
|---|---|---|
| `complement()` | Complète l'automate puis échange les états finaux et non finaux | O(\|Q\|·\|Σ\|+\|E\|) |

**Pourquoi compléter avant de complémenter ?**

Dans un DFA partiel, un mot qui bloque est rejeté. Si on échange uniquement les états finaux et non finaux, ce mot reste rejeté alors qu'il devrait être accepté par le complément.

L'ajout d'un état puits permet donc de rendre explicites toutes les transitions manquantes avant d'inverser les états finaux.

### 5.5 Exemple

```python
from automata_extensions.fa import ExtendedDFA

dfa = ExtendedDFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q0"},
        "q1": {"a": "q2"},
        "q2": {"a": "q2"},
    },
    initial_state="q0",
    final_states={"q2"},
    allow_partial=True,
)

dfa.is_complete()         # False
full = dfa.complete()     # nouvel automate avec un état sink
co = dfa.complement()     # complète puis échange les états finaux
dfa.trace("aaa")          # ('q0', 'q1', 'q2', 'q2')
dfa.is_infinite()         # True
```

### 5.6 Décisions de conception et limites

- `complete()` renvoie le même objet si l'automate est déjà complet.
- Le nom de l'état puits est `sink`, puis `sink_1`, `sink_2`, etc. si ce nom existe déjà.
- `complement()` remplace volontairement `DFA.complement` de `automata-lib`, qui minimise également l'automate. L'objectif est ici de conserver l'algorithme classique du cours.
- Le complément est défini uniquement pour les DFA. Un NFA doit d'abord être déterminisé.
- Pour `ExtendedGNFA`, `is_complete()`, `complete()` et `is_infinite()` lèvent `NotImplementedError`, car les étiquettes sont des expressions régulières.
- Tarjan et la détection de cycle utilisent la récursion et sont donc limités par la profondeur de récursion de Python.
- `trace()` n'est pas disponible pour `ExtendedGNFA`.
- Le test `test_no_name_clash_with_automata_lib` vérifie qu'aucune méthode de l'extension ne masque accidentellement une méthode de la bibliothèque.

---

## 6. Déterminisation et transformations des automates

Cette partie regroupe les transformations qui permettent de passer d'un type d'automate à un autre ou de modifier sa structure tout en conservant certaines propriétés du langage reconnu.

Fichiers principaux : `mixins/analyse.py`, `mixins/conversions.py`, `fa/nfa.py`.

### 6.1 Déterminisme et ε-fermeture

| Méthode | Principe | Complexité |
|---|---|---|
| `is_deterministic()` | Vérifie l'absence d'arêtes ε et d'au plus une transition par couple (état, symbole) | O(\|E\|) |
| `epsilon_closure(q)` | Calcule les états accessibles depuis `q` uniquement par des ε-transitions | O(\|Q\|+\|E\|) |
| `epsilon_closure_of_set(S)` | Calcule la ε-fermeture d'un ensemble d'états | O(\|Q\|+\|E\|) |

La ε-fermeture d'un état est l'ensemble des états que l'on peut atteindre sans lire de symbole.

### 6.2 Déterminisation

| Méthode | Principe | Complexité |
|---|---|---|
| `determinize()` | Construction des sous-ensembles : chaque état du DFA représente un ensemble d'états du NFA | O(2^\|Q\|·\|Σ\|·\|Q\|) au pire |

La déterminisation commence par la ε-fermeture de l'état initial. Pour chaque ensemble d'états et chaque symbole, elle calcule l'ensemble suivant. Seuls les sous-ensembles accessibles sont construits.

L'ensemble vide joue le rôle d'état puits, ce qui permet d'obtenir un DFA complet.

Le nombre d'états peut atteindre 2^n dans le pire cas. Cette croissance exponentielle est une propriété classique de la déterminisation.

### 6.3 Suppression des ε-transitions

| Méthode | Principe | Complexité |
|---|---|---|
| `remove_epsilon_transitions()` | Remplace les transitions en tenant compte des ε-fermetures | O(\|Q\|²·\|Σ\|) |

La nouvelle fonction de transition est définie par :

δ'(q,a) = δ(ε-fermeture(q), a)

Un état devient final si sa ε-fermeture contient au moins un état final.

Par exemple, si :

```text
q0 --a--> q1 --ε--> q2
```

et que `q2` est final, alors `q1` doit devenir final après suppression des ε-transitions. Le mot `a` reste ainsi accepté.

### 6.4 Miroir d'un automate

| Méthode | Principe | Complexité |
|---|---|---|
| `reverse()` | Inverse les transitions, transforme l'ancien état initial en état final et ajoute un nouvel état initial relié aux anciens états finaux par des ε-transitions | O(\|Q\|+\|E\|) |

Un mot est accepté par le miroir si et seulement si son retourné est accepté par l'automate d'origine.

Un automate ne possédant qu'un seul état initial, un nouvel état `start` est nécessaire pour relier les anciens états finaux.

### 6.5 Exemple

```python
from automata_extensions.fa import ExtendedNFA

nfa = ExtendedNFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"": {"q1"}, "a": {"q0"}},
        "q1": {"b": {"q1", "q2"}},
        "q2": {},
    },
    initial_state="q0",
    final_states={"q2"},
)

nfa.is_deterministic()                 # False
dfa = nfa.determinize()                # déterminisation
nfa.remove_epsilon_transitions()       # même langage, sans ε
dfa.reverse().determinize()            # miroir puis déterminisation
nfa.epsilon_closure("q0")              # fermeture ε de q0
```

### 6.6 Décisions de conception et limites

- Les états du DFA obtenu par déterminisation sont des `frozenset` d'états du NFA.
- `determinize()` sur un DFA renvoie l'automate lui-même.
- `remove_epsilon_transitions()` renvoie également le même automate lorsqu'il ne contient aucune ε-transition.
- `reverse()` renvoie toujours un NFA, même lorsqu'il est appliqué à un DFA.
- `reverse()` remplace volontairement `NFA.reverse` de `automata-lib` lorsqu'il existe : notre version accepte également les DFA. Ce remplacement est déclaré dans `tests/test_architecture.py` (`ALLOWED_OVERRIDES`).
- La méthode `predecessors` a été renommée `direct_predecessors`, car `DFA.predecessors` existe déjà dans `automata-lib` et renvoie un générateur. L'écraser aurait changé son type de retour.
- Les constructions `_build_determinized` et `_build_without_epsilon` restent dans `ExtendedNFA`.
- Ces méthodes ne sont pas disponibles pour `ExtendedGNFA`, dont les étiquettes sont des expressions régulières.
- La déterminisation construit l'automate en mémoire et peut donc devenir coûteuse dans le pire cas.

---

## 7. Relations entre automates et langages

Fichiers principaux : `mixins/relations.py` et `mixins/analyse.py`.

Cette partie permet de comparer des automates, de tester des relations entre leurs langages et de construire des contre-exemples.

### 7.1 Produit cartésien

| Méthode | Principe | Complexité |
|---|---|---|
| `product(other, accept)` | Produit cartésien paresseux : parcours en largeur des couples accessibles depuis les états initiaux | O(\|Q₁\|·\|Q₂\|·\|Σ\|) |

Un couple `(p, q)` est final si la fonction `accept(p_final, q_final)` renvoie `True`.

Le produit est paresseux : seuls les couples réellement accessibles sont construits.

### 7.2 Relations entre langages

| Méthode | Principe | Complexité |
|---|---|---|
| `language_subset(other)` | Vérifie si L₁ ⊆ L₂ en testant si L₁ \ L₂ est vide | O(\|Q₁\|·\|Q₂\|·\|Σ\|) |
| `inclusion_counterexample(other)` | Renvoie le mot le plus court de L₁ qui n'appartient pas à L₂ | O(\|Q₁\|·\|Q₂\|·\|Σ\|) |
| `language_equals(other)` | Vérifie la double inclusion des langages | O(\|Q₁\|·\|Q₂\|·\|Σ\|) |
| `distinguishing_word(other)` | Renvoie le mot le plus court de la différence symétrique | O(\|Q₁\|·\|Q₂\|·\|Σ\|) |
| `language_disjoint(other)` | Vérifie si l'intersection des langages est vide | O(\|Q₁\|·\|Q₂\|·\|Σ\|) |
| `is_universal()` | Vérifie si l'automate accepte tous les mots | O(\|Q\|·\|Σ\|+\|E\|) |

**Condition correcte pour l'inclusion :**

L₁ ⊆ L₂ si et seulement si L₁ ∩ ¬L₂ = ∅.

Il ne suffit pas de tester si L₁ ∩ L₂ est vide. Par exemple, L₁ = {a} et L₂ = {b} ont une intersection vide, mais L₁ n'est pas inclus dans L₂.

### 7.3 Isomorphisme

| Méthode | Principe | Complexité |
|---|---|---|
| `is_isomorphic(other)` | Parcours simultané depuis les états initiaux pour construire une bijection entre les états et vérifier les transitions | O(\|Q\|+\|E\|) |

Dans un DFA, depuis un état et un symbole, il n'existe qu'un seul successeur. La bijection est donc imposée par le parcours.

### 7.4 Mot accepté le plus court

| Méthode | Principe | Complexité |
|---|---|---|
| `shortest_word()` | Parcours 0-1 : une ε-transition coûte 0 et une transition qui lit une lettre coûte 1 | O(\|Q\|+\|E\|) |

Valeurs de retour :

- `""` : le mot vide est accepté.
- `None` : le langage est vide.
- Une chaîne : le mot accepté le plus court.

### 7.5 Exemple
```python 
from automata_extensions.fa import ExtendedDFA

a = ExtendedDFA(
    states={"q0", "q1"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q0"},
        "q1": {"a": "q1", "b": "q0"},
    },
    initial_state="q0",
    final_states={"q1"},
)

b = ExtendedDFA(
    states={"p0", "p1"},
    input_symbols={"a", "b"},
    transitions={
        "p0": {"a": "p0", "b": "p1"},
        "p1": {"a": "p0", "b": "p1"},
    },
    initial_state="p0",
    final_states={"p1"},
)

chain = a
other = b

chain.product(other, lambda x, y: x and y)
a.language_subset(b)
a.inclusion_counterexample(b)
a.language_equals(b)
a.distinguishing_word(b)
a.is_isomorphic(b)
a.is_universal()
a.shortest_word()
```

### 7.6 Décisions de conception et limites

- Les relations de langages acceptent des NFA, déterminisés en interne.
- L'isomorphisme exige des automates déterministes et lève `NotImplementedError` sinon.
- Les alphabets différents entraînent un `ValueError` pour les relations de langages.
- `is_isomorphic()` renvoie `False` lorsque les alphabets sont différents.
- `is_isomorphic()` compare uniquement les parties accessibles. Les états inaccessibles sont ignorés.
- L'opérande `other` doit être un automate étendu (`ExtendedDFA` ou `ExtendedNFA`), sinon un `TypeError` est levé.
- Ces méthodes ne sont pas disponibles pour `ExtendedGNFA`.
- La comparaison de deux NFA peut être coûteuse à cause de la déterminisation, exponentielle dans le pire cas.

---

## 8. Préfixes et minimisation

Fichier principal : `mixins/minimisation.py`.

Cette partie regroupe les algorithmes permettant d'étudier les préfixes des langages, de distinguer les états et de construire des automates minimaux.

### 8.1 Langages préfixes clos

| Méthode | Principe | Complexité |
|---|---|---|
| `is_prefix_closed()` | Vérifie que tous les états utiles sont finaux, sur un automate déterministe | O(\|Q\|+\|E\|) |
| `largest_prefix_closed_sublanguage()` | Conserve uniquement les états atteignables depuis l'initial en passant par des états finaux | O(\|Q\|+\|E\|) |

Un langage est préfixe clos si tout préfixe d'un mot accepté est également accepté.

Si le mot vide est rejeté, le plus grand sous-langage préfixe clos est vide, car le mot vide est préfixe de tous les mots.

### 8.2 États distinguables et classes de Myhill–Nerode

| Méthode | Principe | Complexité |
|---|---|---|
| `distinguishable_pairs()` | Table de marquage : marque les paires d'états distinguables jusqu'à stabilité | O(\|Q\|⁴·\|Σ\|) |
| `nerode_classes()` | Raffinement de partition selon l'algorithme de Moore | O(\|Q\|²·\|Σ\|) |

Deux états sont distinguables s'il existe un mot qui, lu depuis ces deux états, conduit l'un vers un état final et l'autre vers un état non final.

Le mot vide distingue immédiatement un état final d'un état non final.

Les deux méthodes calculent la même relation d'indistinguabilité, mais utilisent des approches différentes :

- `distinguishable_pairs()` travaille sur des paires d'états.
- `nerode_classes()` travaille sur des partitions d'états.

Un test vérifie que les deux algorithmes donnent les mêmes classes (`test_two_algorithms_agree`).

### 8.3 Minimalité

| Méthode | Principe | Complexité |
|---|---|---|
| `is_minimal()` | Vérifie que tous les états sont accessibles et que chaque classe d'équivalence est un singleton | O(\|Q\|²·\|Σ\|) |
| `minimize()` | Déterminise, complète, conserve les états accessibles et fusionne les états équivalents | O(\|Q\|²·\|Σ\|) |

Tous les DFA complets qui reconnaissent le même langage possèdent le même DFA minimal à renommage des états près.

### 8.4 Exemple

```python
from automata_extensions.fa import ExtendedDFA, ExtendedNFA

dfa = ExtendedDFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1"},
        "q1": {"b": "q2"},
        "q2": {"a": "q2"},
    },
    initial_state="q0",
    final_states={"q2"},
    allow_partial=True,
)

nfa = ExtendedNFA(
    states={"q0", "q1"},
    input_symbols={"a"},
    transitions={
        "q0": {"a": {"q0", "q1"}},
        "q1": {},
    },
    initial_state="q0",
    final_states={"q1"},
)

dfa.is_minimal()
small = dfa.minimize()
dfa.nerode_classes()
dfa.distinguishable_pairs()
dfa.is_prefix_closed()
nfa.minimize()
```

### 8.5 Décisions de conception et limites

- Les classes et les paires sont calculées sur la version déterministe et complète de l'automate. Elles peuvent donc inclure l'état puits ajouté (`sink`).
- `minimize()` renvoie un DFA complet dont les états sont des `frozenset` des états fusionnés.
- `minimize()` accepte également un NFA.
- `is_minimal()` exige un automate déterministe et lève `NotImplementedError` sinon. Un DFA partiel est évalué après complétion.
- Les algorithmes sont volontairement naïfs, conformément à l'objectif pédagogique du projet.
- L'algorithme de Hopcroft, en O(n log n), n'est pas implémenté.
- `automata-lib` possède sa propre méthode `minify` ; elle n'est pas modifiée.
- Ces méthodes ne sont pas disponibles pour `ExtendedGNFA`.
- `distinguishable_pairs()` peut être lent sur de très grands automates en raison de sa complexité.

---

## 9. Opérations sur les langages

Fichier principal : `mixins/operations.py`.

Cette partie ajoute des opérations permettant de construire de nouveaux automates à partir de langages existants.

### 9.1 Opérations binaires

| Méthode | Principe | Résultat |
|---|---|---|
| `language_union(other)` | Produit cartésien ; un couple est final si au moins un composant est final | DFA complet |
| `language_intersection(other)` | Produit cartésien ; un couple est final si les deux composants sont finaux | DFA complet |
| `language_difference(other)` | Intersection avec le complément de l'autre automate | DFA complet |
| `language_concatenation(other)` | Relie les états finaux du premier automate à l'état initial du second par des ε-transitions | NFA |

### 9.2 Opérations unaires et quotients

| Méthode | Principe | Résultat |
|---|---|---|
| `language_star()` | Ajoute un nouvel état initial et final, relié par des ε-transitions à l'ancien automate | NFA |
| `left_quotient_by_word(w)` | Calcule les états atteints après lecture de `w` et les utilise comme états initiaux | NFA |
| `right_quotient_by_word(w)` | Utilise le miroir, le quotient à gauche par le mot retourné, puis le miroir à nouveau | NFA |
| `brzozowski_minimize()` | Miroir, déterminisation, miroir, déterminisation | DFA minimal complet |

### 9.3 Points théoriques

**Union, intersection et différence**

Ces trois opérations reposent sur le même produit cartésien. Seule la règle qui détermine les couples finaux change :

- Union : `a or b`
- Intersection : `a and b`
- Différence : `a and not b`

Les deux automates sont complétés avant le produit pour traiter correctement les transitions manquantes.

**Concaténation et étoile**

Ces opérations utilisent des ε-transitions pour relier les automates sans avoir besoin de les déterminiser.

Pour l'étoile, le nouvel état initial doit également être final afin d'accepter le mot vide.

**Quotient à gauche**

u⁻¹L = {v | uv ∈ L}

Lire `u` depuis l'état initial permet de déterminer les états à partir desquels le reste du mot doit être reconnu.

**Quotient à droite**

L u⁻¹ = {v | vu ∈ L}

Le quotient à droite est construit à partir du miroir :

(L u⁻¹) = ((uᴿ)⁻¹ Lᴿ)ᴿ

**Algorithme de Brzozowski**

La minimisation de Brzozowski repose sur deux miroirs et deux déterminisations.

Une subtilité a été corrigée grâce aux tests : la première version utilisait `reverse().determinize()` et produisait parfois un état supplémentaire. La cause était l'état artificiel `start` ajouté par `reverse()`.

La version corrigée (`_determinized_reverse`) part directement de l'ensemble des états finaux, sans ajouter cet état artificiel.

Le test `test_brzozowski_gives_the_same_minimal_dfa` compare le résultat à celui de `minimize()` sur plusieurs automates.

### 9.4 Exemple

```python
from automata_extensions.fa import ExtendedDFA

a = ExtendedDFA(
    states={"q0", "q1"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q0"},
        "q1": {"a": "q1", "b": "q0"},
    },
    initial_state="q0",
    final_states={"q1"},
)

b = ExtendedDFA(
    states={"p0", "p1"},
    input_symbols={"a", "b"},
    transitions={
        "p0": {"a": "p0", "b": "p1"},
        "p1": {"a": "p0", "b": "p1"},
    },
    initial_state="p0",
    final_states={"p1"},
)

a.language_union(b)
a.language_difference(b).is_empty()
a.language_concatenation(b).accepts("aaab")
a.language_star().accepts("")
a.left_quotient_by_word("ab")
a.right_quotient_by_word("a")
a.brzozowski_minimize().is_isomorphic(a.minimize())
```

### 9.5 Décisions de conception et limites

- Les méthodes utilisent le préfixe `language_` pour éviter les conflits avec les méthodes déjà présentes dans `automata-lib` (`union`, `intersection`, `difference`, `concatenate`, `kleene_star`, etc.).
- Le même alphabet est exigé pour les opérations binaires. Une différence d'alphabet entraîne un `ValueError`.
- Les types de résultat sont des DFA complets pour les opérations passant par le produit et des NFA pour les constructions utilisant des ε-transitions.
- Un mot est représenté par une chaîne de symboles d'un caractère ou par un tuple de symboles.
- Les tests comparent les résultats de chaque opération aux automates d'origine sur tous les mots jusqu'à une longueur donnée.
- Ces méthodes ne sont pas disponibles pour `ExtendedGNFA`.
- Le produit peut atteindre \|Q₁\|·\|Q₂\| états.
- La minimisation de Brzozowski peut être exponentielle dans le pire cas.

---

## 10. Expressions régulières et automates

Paquet : `automata_extensions/regex/`

Cette partie permet de manipuler les expressions régulières sous forme d'arbres syntaxiques, de calculer leurs dérivées et de construire des automates équivalents.

Elle regroupe également les méthodes permettant de passer d'un automate à une expression régulière à l'aide de l'élimination des états ou des équations d'Arden.

### 10.1 Analyse et représentation des expressions régulières

Fichier : `regex/regex.py`

| Méthode | Principe | Complexité |
|---|---|---|
| `parse(texte)` / `Regex.parse` | Analyseur à descente récursive ; `+` et `?` sont des sucres syntaxiques | O(n) |
| `simplify()` | Simplifie et normalise l'expression | — |
| `nullable()` | Vérifie si l'expression accepte le mot vide | — |
| `alphabet()` | Renvoie les symboles de l'alphabet | — |
| `equivalent(autre)` | Vérifie l'équivalence de deux expressions régulières | — |

`Regex` est représenté par un véritable arbre syntaxique composé d'objets immuables et hashables.

La forme canonique est importante pour éviter de créer plusieurs représentations différentes d'une même expression lors du calcul des dérivées.

Les constructeurs intelligents (`union`, `concat`, `star`) réalisent notamment les simplifications suivantes :

- Union aplatie, triée et sans doublons.
- Élimination de `∅` et de `ε` lorsque cela est possible.
- Simplification de `(r*)*` en `r*`.
- Application des propriétés neutres de l'union et de la concaténation.

### 10.2 Dérivées de Brzozowski

| Méthode | Principe | Complexité |
|---|---|---|
| `derivative(a)` | Calcule la dérivée de l'expression par rapport à un symbole | — |
| `derivative_by_word(w)` | Calcule la dérivée après lecture d'un mot | — |
| `matches(w)` | Calcule les dérivées successives puis vérifie la nullité | Linéaire par lettre |

La dérivée d'une expression régulière par rapport à un symbole `a` est définie par :

```text
D_a(∅) = D_a(ε) = ∅
D_a(b) = ε si b = a, sinon ∅

D_a(r | s) = D_a(r) | D_a(s)

D_a(r s) = D_a(r) s | D_a(s) si r est nullable
           D_a(r) s sinon

D_a(r*) = D_a(r) r*
```

Exemple :

```python
from automata_extensions.regex import parse

r = parse("(a|b)*abb")

r.derivative("a")  # (a|b)*abb|bb
r.matches("aabb")  # True
```

### 10.3 Construction de Thompson

| Méthode | Principe | Complexité |
|---|---|---|
| `to_nfa(alphabet=None)` | Construit un ε-NFA à partir de l'expression régulière, avec un seul état final | O(taille de l'expression) |

La construction de Thompson transforme récursivement chaque opération de l'expression régulière en une petite structure d'automate.

### 10.4 DFA des dérivées

| Méthode | Principe |
|---|---|
| `to_dfa(alphabet=None)` | Construit directement un DFA dont les états sont les dérivées distinctes de l'expression |

Cette construction ne passe pas par un NFA intermédiaire.

La forme canonique des expressions est indispensable pour garantir que le nombre de dérivées distinctes reste fini.

Le DFA obtenu est complet : la dérivée vide `∅` joue le rôle d'état puits.

### 10.5 Équations d'Arden

Fichiers : `regex/equations.py` et `mixins/conversions.py`.

| Méthode | Principe | Complexité |
|---|---|---|
| `arden(a, b)` | Applique le lemme d'Arden : la plus petite solution de X = AX ∪ B est A*B | O(taille) |
| `solve_system(coefficients, constantes)` | Résout un système d'équations par Gauss-Jordan, en utilisant le lemme d'Arden | O(n³) |
| `equation_system()` | Construit le système d'équations associé à un automate | O(\|Q\|+\|E\|) |
| `to_regex_by_equations(order=None)` | Construit une expression régulière à partir du système d'équations de l'automate | O(\|Q\|³) |

Le lemme d'Arden indique que l'équation :

X = AX ∪ B

admet comme plus petite solution :

X = A*B

Pour un automate, on introduit un inconnu `X_q` pour chaque état `q`, représentant le langage accepté depuis cet état.

Le système est ensuite résolu pour obtenir l'expression régulière du langage reconnu depuis l'état initial.

### 10.6 Exemple

```python
from automata_extensions.regex import parse, arden
from automata_extensions.fa import ExtendedDFA

r = parse("(a|b)*abb")

r.derivative("a")
r.matches("aabb")

nfa = r.to_nfa()
dfa = r.to_dfa()

dfa.dot()

automate = dfa

automate.equation_system()
automate.to_regex_by_equations()

parse(automate.to_regex_by_equations())
arden(parse("a"), parse("b"))
```

### 10.7 Décisions de conception et limites

- Les objets `Regex` sont immuables et hashables.
- Les méthodes `to_regex_by_elimination()` et `to_regex_by_equations()` renvoient des chaînes de caractères. `parse()` permet de les convertir en objets `Regex`.
- La syntaxe utilisée est la même dans les différentes méthodes : `|`, `*`, `+`, `?`, juxtaposition, `ε` et `∅`.
- Les symboles de l'alphabet sont des caractères uniques. Les caractères `| * + ? ( ) ε ∅` sont réservés.
- `to_nfa()` et `to_dfa()` exigent un alphabet lorsque l'expression ne contient aucun symbole, comme `ε` ou `∅`.
- Une limite de sécurité de 5000 dérivées évite une construction potentiellement infinie.
- Les méthodes `firstpos` et `followpos` de la construction de Glushkov ne sont pas implémentées.
- La normalisation ne détecte pas toutes les équivalences syntaxiques. Par exemple, `a(b|c)` et `ab|ac` peuvent avoir des formes différentes. La méthode `equivalent()` permet de vérifier leur véritable équivalence.
- Les expressions obtenues ne sont pas nécessairement minimales et peuvent devenir volumineuses.

---

## 11. Élimination des états et génération d'expressions régulières

Fichier principal : `mixins/conversions.py`.

Cette partie permet de transformer un automate en expression régulière grâce à l'algorithme d'élimination des états.

### 11.1 Méthodes disponibles

| Méthode | Principe | Complexité |
|---|---|---|
| `to_regex_by_elimination(order=None)` | Normalise l'automate puis élimine les états un par un pour obtenir une expression régulière | O(\|Q\|³) opérations sur les expressions |
| `state_elimination_steps(order=None)` | Renvoie les étiquettes des arêtes après chaque élimination | Même ordre de complexité |
| `dot()` | Produit une description DOT de l'automate | O(\|Q\|+\|E\|) |
| `svg()` | Génère une représentation SVG avec Graphviz | Dépend de Graphviz |
| `pdf()` | Génère une représentation PDF avec Graphviz | Dépend de Graphviz |
| `png()` | Génère une représentation PNG avec Graphviz | Dépend de Graphviz |
| `tikz(standalone=False)` | Génère du code TikZ en Python pur | O(\|Q\|+\|E\|) |
| `save("fichier.svg")` | Choisit le format de sortie à partir de l'extension du fichier | — |

### 11.2 Principe de l'élimination des états

Pour supprimer un état `q`, chaque chemin :

```text
p → q → r
```

est remplacé par une arête directe :

```text
p → r
```

Si `R(x,y)` désigne l'étiquette de l'arête entre `x` et `y`, la nouvelle étiquette est :

```text
R'(p, r) = R(p, r) | R(p, q) · R(q, q)* · R(q, r)
```

La boucle sur `q` est répétée zéro ou plusieurs fois avant de rejoindre `r`.

L'automate est d'abord normalisé en ajoutant un nouvel état initial sans arête entrante et un nouvel état final sans arête sortante.

Après élimination de tous les états d'origine, il ne reste que l'arête entre ces deux nouveaux états. Son étiquette correspond à l'expression régulière recherchée.

### 11.3 Syntaxe des expressions régulières produites

- `|` : union.
- `*` : étoile.
- Juxtaposition : concaténation.
- `()` : regroupement.
- `ε` : mot vide.
- `∅` : langage vide.

Les symboles de l'alphabet doivent être des caractères uniques autres que `| * + ? ( ) ε ∅`.

Des simplifications sont appliquées pour limiter la taille des expressions produites :

- `ε` est neutre pour la concaténation.
- `(r*)* = r*`.
- `ε | r* = r*`.
- Absorption de `∅`.

### 11.4 Schémas

DFA d'origine :

![DFA d'origine](docs/schemas/dfa_original.svg)

Après émondage :

![DFA émondé](docs/schemas/dfa_emonde.svg)

Après minimisation :

![DFA minimal](docs/schemas/dfa_minimal.svg)

NFA avec ε-transition :

![NFA](docs/schemas/nfa_original.svg)

Après déterminisation :

![NFA déterminisé](docs/schemas/nfa_determinise.svg)

### 11.5 Exemple

```python
from automata_extensions.fa import ExtendedDFA

dfa = ExtendedDFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1"},
        "q1": {"b": "q2"},
        "q2": {"a": "q2"},
    },
    initial_state="q0",
    final_states={"q2"},
    allow_partial=True,
)

dfa.to_regex_by_elimination()
dfa.state_elimination_steps()

print(dfa.dot())

dfa.save("automate.svg")
dfa.save("automate.tex")

dfa.minimize().to_regex_by_elimination()
```

### 11.6 Décisions de conception et limites

- Les expressions régulières sont représentées sous forme de chaînes, comme dans `automata-lib`.
- Le résultat est vérifié par les tests en comparant la regex au moteur `re` de Python sur tous les mots jusqu'à une longueur de 6, pour plusieurs automates.
- DOT et TikZ sont du texte pur et peuvent être générés sans Graphviz.
- Seuls les exports SVG, PDF et PNG nécessitent le programme `dot`.
- Les arêtes parallèles sont fusionnées. Les états-ensembles sont affichés sous la forme `{q0,q1}` et l'ensemble vide sous la forme `∅`.
- L'élimination utilise un graphe interne de chaînes et ne dépend pas de la classe `GNFA` de `automata-lib`.
- L'expression régulière obtenue n'est pas nécessairement minimale et peut devenir volumineuse.
- `tikz()` utilise un placement simple en colonnes, basé sur la distance BFS à l'état initial. Les grands automates peuvent nécessiter des ajustements manuels.
- Les exports SVG, PDF et PNG exigent Graphviz.

-------------------------------------------------------------------
## 12.Classes de Myhill–Nerode, automate résiduel et algèbre des automates

Cette partie étend les fonctionnalités d'analyse des automates avec des outils issus de la théorie algébrique des langages. Elle permet notamment de calculer les classes de Myhill–Nerode d'un langage, de construire son automate résiduel, d'étudier les morphismes entre automates et de calculer son monoïde syntaxique.

L'implémentation repose sur :
- `automata_extensions/fa/mixins/algebra.py` : méthodes algébriques intégrées aux automates étendus ;
- `automata_extensions/algebra/nerode.py` : classes de Myhill–Nerode et construction de l'automate résiduel ;
- `automata_extensions/algebra/monoid.py` : calcul et manipulation du monoïde syntaxique ;
- `tests/test_algebra.py` : tests de validation des fonctionnalités.

### Fonctionnalités

| Point du sujet | Méthode | Principe |
|---|---|---|
| 59 | `myhill_nerode_classes()` | Calcule les classes de Myhill–Nerode du langage en regroupant les mots qui possèdent le même quotient à gauche. Un représentant minimal est choisi pour chaque classe. |
| 59 | `nerode_index()` | Renvoie le nombre de classes de Myhill–Nerode du langage. |
| 60 | `residual_automaton()` | Construit l'automate déterministe minimal à partir des quotients à gauche du langage. |
| 61 | `quotient_by(partition)` | Construit un automate quotient en fusionnant les états appartenant aux mêmes blocs et renvoie également la projection associée. |
| 61 | `is_congruence(partition)` | Vérifie si une partition permet une fusion cohérente des états, en contrôlant les états finaux et les transitions. |
| 61 | `is_morphism(h, autre, strong=False)` | Vérifie si une application entre les états de deux automates respecte les propriétés d'un morphisme. |
| 61 | `find_morphism(autre, strong=True)` | Recherche le morphisme possible entre deux automates déterministes par un parcours simultané de leurs états accessibles. |
| 62 | `syntactic_monoid()` | Calcule le monoïde syntaxique du langage à partir du monoïde de transition de son DFA minimal. |

### Classes de Myhill–Nerode et quotients à gauche

Il faut distinguer deux notions présentes dans le projet :

- `nerode_classes()` regroupe les **états d'un automate** qui sont indistinguables.
- `myhill_nerode_classes()` regroupe les **mots d'un langage** qui ont le même quotient à gauche.

Deux mots \(u\) et \(v\) appartiennent à la même classe si et seulement si :

\[
u^{-1}L=v^{-1}L
\]

Autrement dit, aucun suffixe ne permet de distinguer leur appartenance au langage.

Le théorème de Myhill–Nerode établit que le langage est régulier si et seulement si le nombre de ces classes est fini. Ce nombre correspond alors au nombre d'états du DFA minimal.

Les mots sont explorés par longueur croissante. Chaque classe possède ainsi un représentant de longueur minimale, puis choisi selon l'ordre alphabétique.

### Construction de l'automate résiduel

La méthode `residual_automaton()` construit un automate dont les états représentent les quotients à gauche du langage.

Pour un mot \(u\), l'état correspondant représente :

\[
u^{-1}L=\{v\mid uv\in L\}
\]

Les règles de construction sont les suivantes :

- les états sont les quotients à gauche distincts ;
- l'état initial correspond au quotient \(\varepsilon^{-1}L=L\) ;
- un état est final si son quotient contient le mot vide \(\varepsilon\) ;
- une transition par une lettre \(a\) conduit du quotient \(u^{-1}L\) au quotient \((ua)^{-1}L\).

L'automate obtenu est le DFA minimal du langage. Cette construction constitue une autre méthode de minimisation, en complément de la minimisation par partition de Moore et de l'algorithme de Brzozowski.

### Morphismes et automates quotients

Un morphisme d'automates est une application entre leurs ensembles d'états qui respecte leur structure : état initial, transitions et états finaux.

La méthode `is_morphism()` vérifie ces propriétés. Avec `strong=True`, elle vérifie également la conservation des états non finaux.

La méthode `find_morphism()` recherche une application compatible entre deux automates déterministes en parcourant simultanément leurs états accessibles.

La méthode `is_congruence()` vérifie si une partition permet de fusionner des états sans incohérence :
- les états d'un même bloc doivent avoir le même statut de finalité ;
- pour chaque lettre, leurs transitions doivent conduire à des états appartenant à un même bloc.

La méthode `quotient_by()` construit ensuite l'automate quotient. Chaque bloc devient un état du nouvel automate, et la méthode renvoie également la projection qui associe chaque état initial à son bloc.

Lorsque la partition correspond aux classes de Nerode des états accessibles, le quotient obtenu est le DFA minimal.

### Monoïde syntaxique

Le monoïde syntaxique caractérise les mots selon leur comportement dans tous les contextes possibles.

Deux mots \(u\) et \(v\) sont équivalents si :

\[
\forall x,y\in\Sigma^*,\quad
xuy\in L\Longleftrightarrow xvy\in L
\]

Le produit des classes correspond à la concaténation des mots.

L'implémentation calcule ce monoïde à partir du DFA minimal du langage : chaque mot induit une transformation de ses états. Les transformations sont composées en ajoutant successivement les lettres jusqu'à stabilisation.

Cette construction permet notamment d'étudier :
- les éléments du monoïde ;
- son élément neutre ;
- sa loi de composition ;
- la classe syntaxique d'un mot ;
- la reconnaissance du langage ;
- son apériodicité.

Un monoïde est apériodique si, pour tout élément \(x\), il existe un entier \(n\) tel que :

\[
x^n=x^{n+1}
\]

D'après le théorème de Schützenberger, un langage régulier est sans étoile de Kleene si et seulement si son monoïde syntaxique est apériodique.

Par exemple, le langage \((aa)^*\) possède un monoïde syntaxique non apériodique, isomorphe au groupe cyclique \(\mathbb{Z}/2\mathbb{Z}\).

### Exemples d'utilisation

**Calcul des classes de Myhill–Nerode et construction de l'automate résiduel :**

```python
from automata_extensions.fa import ExtendedDFA

automate = ExtendedDFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q0"},
        "q1": {"a": "q1", "b": "q2"},
        "q2": {"a": "q1", "b": "q0"},
    },
    initial_state="q0",
    final_states={"q2"},
)

for classe in automate.myhill_nerode_classes():
    print(classe.label, classe.is_final)

residuel = automate.residual_automaton()
```

**Construction d'un automate quotient :**

```python
from automata_extensions.fa import ExtendedDFA

accessible = ExtendedDFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a"},
    transitions={
        "q0": {"a": "q1"},
        "q1": {"a": "q2"},
        "q2": {"a": "q2"},
    },
    initial_state="q0",
    final_states={"q2"},
)

blocs = accessible.nerode_classes()

quotient, projection = accessible.quotient_by(blocs)

accessible.is_morphism(
    projection,
    quotient,
    strong=True
)
```

**Calcul du monoïde syntaxique :**

```python
from automata_extensions.fa import ExtendedDFA

automate = ExtendedDFA(
    states={"q0", "q1"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q0"},
        "q1": {"a": "q1", "b": "q0"},
    },
    initial_state="q0",
    final_states={"q1"},
)

monoide = automate.syntactic_monoid()

monoide.class_of("aabaa")
monoide.multiply("b", "b")
monoide.is_aperiodic()
```

### Vérification et tests

Les fonctionnalités sont vérifiées dans `tests/test_algebra.py`, qui contient 117 tests.

Les tests portent notamment sur :

- l'égalité entre le nombre de classes de Myhill–Nerode et le nombre d'états du DFA minimal ;
- la construction et le comportement de l'automate résiduel ;
- la cohérence des morphismes et des automates quotients ;
- les propriétés algébriques du monoïde syntaxique : associativité, élément neutre et reconnaissance du langage ;
- la vérification de l'équivalence syntaxique à partir de la définition, en étudiant des mots et des contextes de longueur bornée ;
- l'apériodicité des monoïdes.

Des tests supplémentaires vérifient que les algorithmes détectent plusieurs erreurs volontairement introduites dans leur implémentation.

### Décisions de conception et limites

- Les quotients à gauche sont comparés par égalité de langage (`language_equals`), et non par comparaison structurelle des automates.
- Le représentant d'une classe est le mot le plus court, puis le premier selon l'ordre alphabétique. Le symbole `ε` représente le mot vide.
- `is_morphism()` vérifie l'application sur les états accessibles ; les états inaccessibles sont ignorés.
- `quotient_by()` renvoie un DFA lorsque le quotient reste déterministe, et un NFA dans le cas contraire.
- Le monoïde syntaxique est calculé sur le DFA minimal afin que deux automates reconnaissant le même langage conduisent au même monoïde.

**Limites :**
- Les mots sont représentés par des chaînes de symboles d'un seul caractère.
- Le monoïde peut contenir jusqu'à \(n^n\) transformations pour un automate à \(n\) états. Son calcul est donc destiné aux automates de petite taille.
- La construction proposée est celle de l'automate des quotients, qui est le DFA minimal ; elle ne construit pas l'automate résiduel non déterministe canonique (RFSA).
- `find_morphism()` est limité aux automates déterministes.
## 13. Vérification et tests

Les tests unitaires sont regroupés dans le dossier `tests/`.

Ils vérifient notamment :

- Les parcours et l'accessibilité.
- Les états utiles et l'émondage.
- Les cycles et les composantes fortement connexes.
- Le langage vide et le langage infini.
- La complétion et le complément.
- La déterminisation et la suppression des ε-transitions.
- Les relations entre automates.
- Les classes de Myhill–Nerode et la minimisation.
- Les opérations sur les langages.
- L'élimination des états et les exports.
- Les expressions régulières, les dérivées, Thompson et les équations d'Arden.
- L'immuabilité des automates et les conflits éventuels avec les méthodes de `automata-lib`.

Pour exécuter l'ensemble des tests :

```powershell
python -m pytest
```

Pour obtenir le détail de chaque test :

```powershell
python -m pytest -v
```

---

## 14. Licence et crédits

Ce projet utilise la bibliothèque [`automata-lib`](https://github.com/caleb531/automata), développée initialement par Caleb Evans.

La bibliothèque d'origine est distribuée sous licence MIT. Son auteur et son projet original sont crédités ici.

L'extension conserve la licence MIT et ajoute des fonctionnalités sans modifier directement le code source de `automata-lib`.