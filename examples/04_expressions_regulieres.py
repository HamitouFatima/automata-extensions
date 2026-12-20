"""Exemple 4 — Expressions régulières : AST, dérivées de Brzozowski, Thompson, Glushkov, équivalence.

Lancer :  python examples/04_expressions_regulieres.py
"""

from _common import show
from automata_extensions import parse

r = parse("(a|b)*abb")
show("expression (forme canonique)", r)                    # (a|b)*abb
show("nullable()", r.nullable())                           # False
show("dérivée par a", r.derivative("a"))                   # (a|b)*abb|bb
show("dérivée par le mot 'abb'", r.derivative_by_word("abb"))   # (a|b)*abb|ε
show("matches('aabb')", r.matches("aabb"))                 # True
show("positions / firstpos / lastpos", (r.positions(), sorted(r.firstpos()), sorted(r.lastpos())))
show("followpos", {i: sorted(s) for i, s in r.followpos().items()})
show("Thompson : nombre d'états", len(r.to_nfa().states))
show("Glushkov : nombre d'états", len(r.to_glushkov_nfa().states))   # 6 = positions + 1
show("DFA des dérivées : états", len(r.to_dfa().states))             # 4
show("simplify('a|a|∅')", parse("a|a|∅").simplify())                 # a
show("(a|b)* ≡ (a*b*)*", parse("(a|b)*").equivalent(parse("(a*b*)*")))   # True
show("a* ≡ a+", parse("a*").equivalent(parse("a+")))                 # False
print(r.to_dfa().distinguishing_word(parse("(a|b)*ab").to_dfa("ab")))   # ab  (mot qui les distingue)
