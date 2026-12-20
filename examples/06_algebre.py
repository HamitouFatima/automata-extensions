"""Exemple 6 — Algèbre : Myhill-Nerode, automate résiduel, quotient par congruence, monoïde syntaxique,
systèmes d'équations (Arden), états distinguables.

Lancer :  python examples/06_algebre.py
"""

from _common import show
from automata_extensions import ExtendedDFA

# Mots de {a,b}* dont le nombre de a est pair (L).
dfa = ExtendedDFA(
    states={"e", "o", "z"}, input_symbols={"a", "b"},
    transitions={"e": {"a": "o", "b": "e"}, "o": {"a": "e", "b": "o"}, "z": {"a": "e", "b": "z"}},
    initial_state="e", final_states={"e"},
)
for cls in dfa.myhill_nerode_classes():
    print(f"classe de '{cls.label}' : final={cls.is_final}")       # 2 classes : ε et a
show("indice de Nerode", dfa.nerode_index())                        # 2
show("états équivalents", dfa.nerode_classes())                     # {{e}, {o, z}}
show("paires distinguables", {tuple(sorted(p)) for p in dfa.distinguishable_pairs()})
show("automate résiduel ≅ minimal", dfa.residual_automaton().is_isomorphic(dfa.minimize()))   # True

# Quotient par la congruence {e},{o,z} (o et z sont équivalents) : 2 états.
partition = [{"e"}, {"o", "z"}]
show("est une congruence ?", dfa.is_congruence(partition))          # True
quotient, projection = dfa.quotient_by(partition)
show("états du quotient", len(quotient.states))                      # 2
show("projection = morphisme ?", dfa.is_morphism(projection, quotient, strong=True))   # True

# Monoïde syntaxique (ici Z/2Z : le groupe à deux éléments, éléments ε et a).
monoid = dfa.syntactic_monoid()
print(monoid)

# Systèmes d'équations et lemme d'Arden.
for equation in dfa.equation_system():
    print(equation)
show("regex par Arden", dfa.to_regex("equations"))
show("regex par élimination", dfa.to_regex("elimination"))
show("équivalentes ?", dfa.to_regex("equations").equivalent(dfa.to_regex("elimination")))   # True
