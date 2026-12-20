"""Exemple 1 — Analyse d'un DFA : accessibilité, émondage, complétion, minimisation.

Lancer :  python examples/01_analyse_dfa.py
"""

from _common import show
from automata_extensions import ExtendedDFA

# q3 est inaccessible, q4 est un état puits (accessible mais jamais coaccessible).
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
    allow_partial=True,          # transitions manquantes autorisées
)

show("bfs()", dfa.bfs())                                   # (q0, q1, q4, q2)
show("accessible_states()", dfa.accessible_states())       # {q0, q1, q2, q4}
show("coaccessible_states()", dfa.coaccessible_states())   # {q0, q1, q2, q3}
show("useful_states()", dfa.useful_states())               # {q0, q1, q2}
show("is_trim()", dfa.is_trim())                           # False
show("trim().states", dfa.trim().states)                   # {q0, q1, q2}
show("is_complete()", dfa.is_complete())                   # False
show("complete().states", dfa.complete().states)           # {q0, q1, q2, q3, q4, sink}
show("is_infinite()", dfa.is_infinite())                   # True  (boucle a sur q2)
show("shortest_word()", dfa.shortest_word())               # aa
show("strongly_connected_components()", dfa.strongly_connected_components())
show("minimize().states count", len(dfa.minimize().states))  # 4  (q2, q1, q0 et le puits)
show("minimize().is_minimal()", dfa.minimize().is_minimal())  # True
# Exécution détaillée d'un mot :
print(dfa.run("aaa"))                                      # q0 → q1 → q2 → q2 → accept
print(dfa.run("ab").describe())                            # q0 -a-> q1 -b-> ✗ (blocked) : reject
