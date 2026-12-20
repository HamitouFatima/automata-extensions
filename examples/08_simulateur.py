"""Exemple 8 — Simulateur : exécution détaillée et animation HTML.

Lancer :  python examples/08_simulateur.py
Puis ouvrir examples/output/simulateur.html dans un navigateur : saisir un mot,
« Suivant » / « Précédent » / « Lecture automatique ».
"""

from _common import OUTPUT
from automata_extensions import parse

nfa = parse("(a|b)*abb").to_glushkov_nfa()        # un NFA sans ε-transition

execution = nfa.run("aabb")
print(execution)             # {q0} → {q1,q2,q3} → ... → accept   (ensembles d'états actifs)
print(execution.describe())
print("chemin acceptant :", " → ".join(execution.path))
print(nfa.run("abab"))       # ... → reject

page = nfa.animate("aabb", path=OUTPUT / "simulateur.html")   # page autonome, fonctionne hors ligne
print("page écrite :", OUTPUT / "simulateur.html", f"({len(page)} caractères)")
