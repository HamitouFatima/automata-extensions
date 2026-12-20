"""Exemple 3 — Opérations sur les langages, dont le shuffle, et la classe Language.

Lancer :  python examples/03_operations_langages.py
"""

from _common import show
from automata_extensions import Language, parse

ab = parse("ab").to_dfa("abc")
c = parse("c").to_dfa("abc")

shuffle = ab.language_shuffle(c)
show("shuffle(ab, c)", sorted(w for w in Language(shuffle).words(3)))   # ['abc', 'acb', 'cab']

# Avec la classe Language (alphabet commun obligatoire) :
L1 = Language.from_regex("a*b", "ab")
L2 = Language.from_regex("ab*", "ab")
show("L1 ∪ L2 == a*b|ab*", (L1 | L2) == Language.from_regex("a*b|ab*", "ab"))   # True
show("L1 ∩ L2 mots", list((L1 & L2).words(4)))                                   # ['ab']
show("L1 ∖ L2 mots (≤3)", list((L1 - L2).words(3)))                              # ['b', 'aab']
show("L1 · L2 accepte 'baab'", (L1 + L2).accepts("baab"))                        # False
show("L1* accepte 'abb'", L1.star().accepts("abb"))                              # True
show("miroir de L1 == b a*", L1.reverse() == Language.from_regex("ba*", "ab"))   # True
show("shuffle(L1, L2) accepte 'aabb'", L1.shuffle(L2).accepts("aabb"))           # True
show("quotient gauche par 'a'", list(L1.left_quotient("a").words(3)))            # ['b', 'ab', 'aab']
show("quotient droit par 'b'", list(L1.right_quotient("b").words(3)))            # ['', 'a', 'aa', 'aaa']
show("complément accepte 'aab'", (~L1).accepts("aab"))                           # False
show("L1 ⊆ L1 ∪ L2", L1 <= (L1 | L2))                                            # True

# Automate de L1 ∩ L2, vu comme DFA, puis regex et grammaire :
show("regex de L1 ∩ L2", (L1 & L2).to_regex())                                   # ab
print((L1 & L2).to_grammar())
