"""Parse (derivation) trees."""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from ..graphviz_utils import dot_escape, run_graphviz

EPSILON = "ε"


@dataclass(frozen=True)
class ParseTree:
    """A derivation tree: a node is labelled by a symbol, its children read left to right.

    Inner nodes are variables; leaves are terminals, or ``ε`` for an empty
    right-hand side. The word of the tree is the concatenation of its leaves.
    """

    label: str
    children: Tuple["ParseTree", ...] = ()

    # ------------------------------------------------------------------
    # Basic properties
    # ------------------------------------------------------------------
    def is_leaf(self) -> bool:
        """True if the node has no child."""
        return not self.children

    def leaves(self) -> Tuple[str, ...]:
        """The labels of the leaves from left to right (``ε`` leaves excluded)."""
        if self.is_leaf():
            return () if self.label == EPSILON else (self.label,)
        return tuple(leaf for child in self.children for leaf in child.leaves())

    def word(self) -> str:
        """The word derived by the tree (its frontier)."""
        return "".join(self.leaves())

    def depth(self) -> int:
        """Height of the tree (a leaf has depth 0)."""
        return 0 if self.is_leaf() else 1 + max(child.depth() for child in self.children)

    def size(self) -> int:
        """Number of nodes."""
        return 1 + sum(child.size() for child in self.children)

    # ------------------------------------------------------------------
    # Derivations read from the tree
    # ------------------------------------------------------------------
    def rules(self) -> Tuple[Tuple[str, Tuple[str, ...]], ...]:
        """The rules used, in pre-order: this is the leftmost derivation.

        Each rule is ``(variable, right-hand side)``; the right-hand side of an
        ε-rule is the empty tuple.
        """
        if self.is_leaf():
            return ()
        rhs = tuple(child.label for child in self.children if child.label != EPSILON or child.children)
        result: List[Tuple[str, Tuple[str, ...]]] = [(self.label, rhs)]
        for child in self.children:
            result.extend(child.rules())
        return tuple(result)

    def _derivation(self, rightmost: bool) -> Tuple[Tuple[str, ...], ...]:
        current: List["ParseTree"] = [self]
        steps = [(self.label,)]
        while True:
            inner = [index for index, node in enumerate(current) if node.children]
            if not inner:
                break
            index = inner[-1] if rightmost else inner[0]
            replacement = [c for c in current[index].children if c.label != EPSILON or c.children]
            current = current[:index] + replacement + current[index + 1:]
            steps.append(tuple(node.label for node in current))
        return tuple(steps)

    def leftmost_derivation(self) -> Tuple[Tuple[str, ...], ...]:
        """The sentential forms of the leftmost derivation (always expand the leftmost variable)."""
        return self._derivation(rightmost=False)

    def rightmost_derivation(self) -> Tuple[Tuple[str, ...], ...]:
        """The sentential forms of the rightmost derivation."""
        return self._derivation(rightmost=True)

    def derivation_string(self, rightmost: bool = False) -> str:
        """The derivation written ``S ⇒ aSb ⇒ aabb`` (``ε`` for the empty form)."""
        steps = self._derivation(rightmost)
        spaced = any(len(symbol) > 1 for form in steps for symbol in form)
        glue = " " if spaced else ""
        return " ⇒ ".join(glue.join(form) or EPSILON for form in steps)

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------
    def to_text(self) -> str:
        """The tree drawn with text characters, one node per line."""
        lines = [self.label]

        def walk(node: "ParseTree", prefix: str) -> None:
            for position, child in enumerate(node.children):
                last = position == len(node.children) - 1
                lines.append(prefix + ("└── " if last else "├── ") + child.label)
                walk(child, prefix + ("    " if last else "│   "))

        walk(self, "")
        return "\n".join(lines)

    def to_dot(self) -> str:
        """The tree in Graphviz DOT (children kept in left-to-right order)."""
        lines = [
            "digraph tree {",
            "  graph [ordering=out];",
            '  node [fontname="Helvetica"];',
        ]
        counter = [0]

        def visit(node: "ParseTree") -> int:
            number = counter[0]
            counter[0] += 1
            shape = "plaintext" if node.is_leaf() else "ellipse"
            lines.append(f'  t{number} [label="{dot_escape(node.label)}", shape={shape}];')
            for child in node.children:
                lines.append(f"  t{number} -> t{visit(child)};")
            return number

        visit(self)
        lines.append("}")
        return "\n".join(lines) + "\n"

    def svg(self) -> str:
        """SVG drawing of the tree (needs Graphviz)."""
        return run_graphviz(self.to_dot(), "svg").decode("utf-8")

    def save(self, path) -> None:
        """Write the tree to a file: ``.dot``, ``.svg``, ``.pdf``, ``.png`` or ``.txt``."""
        path = Path(path)
        suffix = path.suffix.lower()
        if suffix == ".dot":
            path.write_text(self.to_dot(), encoding="utf-8")
        elif suffix == ".txt":
            path.write_text(self.to_text() + "\n", encoding="utf-8")
        elif suffix in (".svg", ".pdf", ".png"):
            path.write_bytes(run_graphviz(self.to_dot(), suffix[1:]))
        else:
            raise ValueError(f"unsupported format {suffix!r}: use .dot, .txt, .svg, .pdf or .png")
