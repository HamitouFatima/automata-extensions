"""Visualisation mixin: DOT, SVG, PDF, PNG (through Graphviz) and TikZ (pure Python).

``dot()``, ``tikz()`` and ``svg(engine="builtin")`` only build text and need no
external program. ``svg()``, ``pdf()`` and ``png()`` call the Graphviz ``dot``
executable by default.
"""

from ..._order import canon_repr
import shutil
from collections import deque
from pathlib import Path
from typing import Dict, List, Tuple

from ...graphviz_utils import dot_escape, run_graphviz
from .._svg import automaton_svg


def _pretty(state) -> str:
    """Readable name of a state (sets and tuples are shown sorted)."""
    if isinstance(state, (set, frozenset)):
        return "{" + ",".join(sorted(_pretty(item) for item in state)) + "}" if state else "∅"
    if isinstance(state, tuple):
        return "(" + ",".join(_pretty(item) for item in state) + ")"
    return str(state)


def _latex_escape(text: str) -> str:
    table = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
        "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}", "ε": r"$\varepsilon$", "∅": r"$\emptyset$",
    }
    return "".join(table.get(char, char) for char in text)


class VisualisationMixin:
    """Export of an automaton as a picture or as source code. No state."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------
    def _state_ids(self) -> Dict[object, int]:
        """A stable number for each state (sorted by repr)."""
        return {state: number for number, state in enumerate(sorted(self.states, key=canon_repr))}

    def _grouped_edges(self) -> Dict[Tuple[object, object], List[str]]:
        """Edges (source, target) -> sorted labels (parallel edges are merged)."""
        grouped: Dict[Tuple[object, object], set] = {}
        for source, target, label in self._edges():
            text = "ε" if self._is_epsilon(label) else str(label)
            grouped.setdefault((source, target), set()).add(text)
        return {key: sorted(labels) for key, labels in grouped.items()}

    # ------------------------------------------------------------------
    # 40. DOT
    # ------------------------------------------------------------------
    def dot(self) -> str:
        """Description of the automaton in the Graphviz DOT language.

        Final states are double circles; an arrow comes out of an invisible
        point into the initial state; parallel edges are merged (labels
        joined by a comma). Needs no external program.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        ids = self._state_ids()
        finals = self._final_states()
        lines = [
            "digraph automaton {",
            "  rankdir=LR;",
            '  node [fontname="Helvetica"];',
            '  edge [fontname="Helvetica"];',
            '  __start [shape=point, label=""];',
        ]
        for state, number in ids.items():
            shape = "doublecircle" if state in finals else "circle"
            lines.append(f'  n{number} [label="{dot_escape(_pretty(state))}", shape={shape}];')
        lines.append(f"  __start -> n{ids[self.initial_state]};")
        for (source, target), labels in sorted(
            self._grouped_edges().items(), key=lambda item: (ids[item[0][0]], ids[item[0][1]])
        ):
            text = dot_escape(", ".join(labels))
            lines.append(f'  n{ids[source]} -> n{ids[target]} [label="{text}"];')
        lines.append("}")
        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------------
    # 41. SVG / PDF / PNG through Graphviz
    # ------------------------------------------------------------------
    def _run_graphviz(self, output_format: str) -> bytes:
        """Run the Graphviz ``dot`` program on ``self.dot()``."""
        return run_graphviz(self.dot(), output_format)

    def svg(self, engine: str = "graphviz") -> str:
        """SVG drawing of the automaton.

        Parameters
        ----------
        engine : {"graphviz", "builtin", "auto"}
            ``"graphviz"`` (default) needs the Graphviz ``dot`` program;
            ``"builtin"`` uses a small pure-Python drawing (simple layered
            layout, no external program); ``"auto"`` tries Graphviz first and
            falls back to the built-in drawing if it is not installed.

        Raises
        ------
        RuntimeError
            If Graphviz is required but missing, or fails.
        ValueError
            If ``engine`` is unknown.

        Complexity
        ----------
        O(|Q| + |E| log |E|) (plus the time of Graphviz).
        """
        if engine not in ("graphviz", "builtin", "auto"):
            raise ValueError(f"unknown engine {engine!r}: use 'graphviz', 'builtin' or 'auto'")
        if engine == "builtin":
            return automaton_svg(self, _pretty)
        try:
            return self._run_graphviz("svg").decode("utf-8")
        except RuntimeError:
            if engine == "graphviz" or shutil.which("dot") is not None:
                raise
            return automaton_svg(self, _pretty)

    def pdf(self) -> bytes:
        """PDF drawing of the automaton, as bytes (needs Graphviz)."""
        return self._run_graphviz("pdf")

    def png(self) -> bytes:
        """PNG drawing of the automaton, as bytes (needs Graphviz)."""
        return self._run_graphviz("png")

    # ------------------------------------------------------------------
    # 41. TikZ (no external program: layers computed by a BFS)
    # ------------------------------------------------------------------
    def tikz(self, standalone: bool = False) -> str:
        """TikZ code of the automaton (uses the ``automata`` TikZ library).

        States are placed in columns by breadth-first distance from the
        initial state (inaccessible states go in a last column). With
        ``standalone=True`` a complete compilable LaTeX document is returned.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        ids = self._state_ids()
        finals = self._final_states()
        adjacency = self._adjacency()
        depth = {self.initial_state: 0}
        queue = deque([self.initial_state])
        while queue:
            current = queue.popleft()
            for neighbour in adjacency[current]:
                if neighbour not in depth:
                    depth[neighbour] = depth[current] + 1
                    queue.append(neighbour)
        last = max(depth.values()) + 1
        layers: Dict[int, list] = {}
        for state in sorted(self.states, key=canon_repr):
            layers.setdefault(depth.get(state, last), []).append(state)

        lines = ["\\begin{tikzpicture}[->, >=Stealth, auto, semithick, node distance=3cm]"]
        for level, members in sorted(layers.items()):
            for row, state in enumerate(members):
                styles = ["state"]
                if state == self.initial_state:
                    styles.append("initial")
                if state in finals:
                    styles.append("accepting")
                x = 3.0 * level
                y = -2.4 * (row - (len(members) - 1) / 2)
                lines.append(
                    f"  \\node[{', '.join(styles)}] (s{ids[state]}) at ({x:g}, {y:g}) "
                    f"{{{_latex_escape(_pretty(state))}}};"
                )
        grouped = self._grouped_edges()
        lines.append("  \\path")
        for (source, target), labels in sorted(
            grouped.items(), key=lambda item: (ids[item[0][0]], ids[item[0][1]])
        ):
            if source == target:
                style = "[loop above]"
            elif (target, source) in grouped:
                style = "[bend left]"
            else:
                style = ""
            text = _latex_escape(", ".join(labels))
            lines.append(f"    (s{ids[source]}) edge {style} node {{{text}}} (s{ids[target]})")
        lines.append("  ;")
        lines.append("\\end{tikzpicture}")
        body = "\n".join(lines) + "\n"
        if not standalone:
            return body
        return (
            "\\documentclass[tikz, border=5pt]{standalone}\n"
            "\\usetikzlibrary{automata, arrows.meta}\n"
            "\\begin{document}\n" + body + "\\end{document}\n"
        )

    # ------------------------------------------------------------------
    # Save to a file
    # ------------------------------------------------------------------
    def save(self, path) -> None:
        """Write the automaton to a file; the extension chooses the format.

        Supported: ``.dot``, ``.svg``, ``.pdf``, ``.png`` (the last three
        need Graphviz), ``.tex`` (standalone TikZ document) and ``.html``
        (interactive simulator, see ``animate``; needs no Graphviz).
        """
        path = Path(path)
        suffix = path.suffix.lower()
        if suffix == ".dot":
            path.write_text(self.dot(), encoding="utf-8")
        elif suffix == ".svg":
            path.write_text(self.svg(), encoding="utf-8")
        elif suffix == ".pdf":
            path.write_bytes(self.pdf())
        elif suffix == ".png":
            path.write_bytes(self.png())
        elif suffix == ".tex":
            path.write_text(self.tikz(standalone=True), encoding="utf-8")
        elif suffix in (".html", ".htm"):
            path.write_text(self.animate(), encoding="utf-8")
        else:
            raise ValueError(
                f"unsupported format {suffix!r}: use .dot, .svg, .pdf, .png, .tex or .html"
            )
