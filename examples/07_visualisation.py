"""Exemple 7 — Visualisation : DOT, SVG, PDF, PNG, TikZ/LaTeX.

Lancer :  python examples/07_visualisation.py
Les fichiers sont écrits dans examples/output/. DOT, TikZ et le SVG « builtin » ne
demandent aucun programme externe ; SVG/PDF/PNG via Graphviz demandent le programme ``dot``.
"""

import shutil

from _common import OUTPUT
from automata_extensions import parse

automate = parse("(a|b)*abb").to_dfa().minimize()

automate.save(OUTPUT / "automate.dot")        # texte DOT
automate.save(OUTPUT / "automate.tex")        # document LaTeX/TikZ complet (pdflatex)
(OUTPUT / "automate_builtin.svg").write_text(automate.svg(engine="builtin"), encoding="utf-8")   # sans Graphviz
print("écrit : automate.dot, automate.tex, automate_builtin.svg")

if shutil.which("dot"):
    for extension in (".svg", ".pdf", ".png"):
        automate.save(OUTPUT / f"automate{extension}")
    print("écrit : automate.svg, automate.pdf, automate.png (Graphviz)")
else:
    print("Graphviz absent : SVG/PDF/PNG « Graphviz » non générés (installer le programme 'dot').")
print(automate.dot().splitlines()[0])         # digraph automaton {
