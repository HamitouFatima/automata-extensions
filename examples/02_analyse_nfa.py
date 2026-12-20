"""Exemple 2 — Analyse d'un NFA avec ε-transitions : fermetures, déterminisation, exécution.

Lancer :  python examples/02_analyse_nfa.py
"""

from _common import show
from automata_extensions import ExtendedNFA

# Mots a^n b^+ (n >= 0), avec une ε-transition q0 -> q1.
nfa = ExtendedNFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={"q0": {"": {"q1"}, "a": {"q0"}}, "q1": {"b": {"q1", "q2"}}, "q2": {}},
    initial_state="q0",
    final_states={"q2"},
)

show("epsilon_closure('q0')", nfa.epsilon_closure("q0"))            # {q0, q1}
show("is_deterministic()", nfa.is_deterministic())                  # False
show("remove_epsilon_transitions().is_deterministic()", nfa.remove_epsilon_transitions().is_deterministic())
dfa = nfa.determinize()
show("determinize(): nombre d'états", len(dfa.states))
show("minimize(): nombre d'états", len(nfa.minimize().states))      # 3
show("reverse() accepte 'baa'", nfa.reverse().accepts("baa"))       # True
show("complement() accepte 'aab'", nfa.complement().accepts("aab"))  # False
print(nfa.run("aab"))     # {q0,q1} → {q0,q1} → {q0,q1} → {q1,q2} → accept   (ensembles d'états actifs)
print(nfa.run("aba"))     # {q0,q1} → {q0,q1} → {q1,q2} → ✗ → reject
show("to_regex()", nfa.to_regex())                                  # a*b*b  (équivalente à a*bb*)
show("to_regex('equations')", nfa.to_regex("equations"))
