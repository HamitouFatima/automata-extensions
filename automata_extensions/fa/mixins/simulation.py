"""Simulation mixin: detailed execution of a word and HTML animation.

``run(word)`` returns an ``Execution`` (immutable): the configuration of the
automaton after each letter, the verdict and, when possible, one path of
states. ``animate()`` builds a *self-contained* HTML page (no server, no
internet access, no library) in which the user types a word and steps
through the computation on a drawing of the automaton.
"""

from ..._order import canon_repr
import json
import re
from collections import deque
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Dict, FrozenSet, Hashable, Iterable, List, Optional, Tuple

from .._html import PAGE_TEMPLATE
from .._svg import automaton_svg
from ...graphviz_utils import run_graphviz
from .visualisation import _pretty

State = Hashable


def _set_text(states: Iterable[State]) -> str:
    """A set of states as ``{q0,q1}`` (sorted), ``∅`` when empty."""
    return _pretty(frozenset(states))


@dataclass(frozen=True)
class Execution:
    """Result of ``run(word)``: how the automaton reads a word.

    Attributes
    ----------
    word : str
        The word that was read.
    configurations : tuple of frozenset
        ``configurations[k]`` is the set of active states after reading the
        first ``k`` letters (epsilon closures included). It has a single
        element for a DFA. The tuple stops at the first empty set: the
        automaton is blocked and cannot read the following letters.
    accepted : bool
        True if the whole word was read and a final state is active.
    blocked_at : int or None
        Index of the letter that could not be read (no active state could move),
        or None if the whole word was read.
    path : tuple of states
        One accepting path (epsilon moves included) if the word is accepted.
        If it is rejected: the states visited by a deterministic automaton
        until it stops, and ``()`` for a non-deterministic one.
    """

    word: str
    configurations: Tuple[FrozenSet[State], ...]
    accepted: bool
    blocked_at: Optional[int]
    path: Tuple[State, ...]
    deterministic: bool

    @property
    def steps(self) -> Tuple[Tuple[FrozenSet[State], str, FrozenSet[State]], ...]:
        """The steps ``(configuration before, letter read, configuration after)``."""
        return tuple(
            (self.configurations[k], self.word[k], self.configurations[k + 1])
            for k in range(len(self.configurations) - 1)
        )

    @property
    def verdict(self) -> str:
        """``"accept"`` or ``"reject"``."""
        return "accept" if self.accepted else "reject"

    def _labels(self) -> List[str]:
        """Text of each configuration (a state for a DFA, a set otherwise)."""
        if self.deterministic:
            return [_pretty(next(iter(c))) if c else "✗" for c in self.configurations]
        return [_set_text(c) if c else "✗" for c in self.configurations]

    def describe(self) -> str:
        """The run with the letters on the arrows: ``q0 -a-> q1 -b-> q2 : accept``."""
        labels = self._labels()
        text = labels[0]
        for k in range(1, len(labels)):
            text += f" -{self.word[k - 1]}-> {labels[k]}"
        if self.blocked_at is not None:
            text += " (blocked)"
        return f"{text} : {self.verdict}"

    def __str__(self) -> str:
        """The run as ``q0 → q1 → q4 → q2 → accept``."""
        parts = self._labels()                 # a blocked run ends with "✗"
        parts.append(self.verdict)
        return " → ".join(parts)


class SimulationMixin:
    """Detailed execution and HTML animation. No state, no ``__init__``."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # Moves
    # ------------------------------------------------------------------
    def _moves(self) -> Dict[Tuple[State, str], FrozenSet[State]]:
        """``(state, letter) -> targets`` for the non-epsilon edges."""
        moves: Dict[Tuple[State, str], set] = {}
        for source, target, symbol in self._edges():
            if not self._is_epsilon(symbol):
                moves.setdefault((source, symbol), set()).add(target)
        return {key: frozenset(value) for key, value in moves.items()}

    def _check_word(self, word: Iterable[str]) -> Tuple[str, ...]:
        """The letters of ``word``; ValueError for a symbol outside the alphabet."""
        letters = tuple(word)
        for letter in letters:
            if letter not in self.input_symbols:
                raise ValueError(f"symbol {letter!r} is not in the alphabet")
        return letters

    def _accepting_path(self, letters: Tuple[str, ...]) -> Tuple[State, ...]:
        """Shortest path of states reading ``letters`` from the initial to a final state.

        Breadth-first search in the product (state, position); epsilon edges
        keep the position. Returns ``()`` if there is none.
        """
        outgoing: Dict[State, List[Tuple[object, State]]] = {state: [] for state in self.states}
        for source, target, symbol in sorted(self._edges(), key=canon_repr):
            outgoing[source].append((symbol, target))
        finals = self._final_states()
        start = (self.initial_state, 0)
        parent = {start: None}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            state, position = node
            if position == len(letters) and state in finals:
                path = []
                while node is not None:
                    path.append(node[0])
                    node = parent[node]
                return tuple(reversed(path))
            for symbol, target in outgoing[state]:
                if self._is_epsilon(symbol):
                    following = (target, position)
                elif position < len(letters) and symbol == letters[position]:
                    following = (target, position + 1)
                else:
                    continue
                if following not in parent:
                    parent[following] = node
                    queue.append(following)
        return ()

    # ------------------------------------------------------------------
    # 16. Detailed execution
    # ------------------------------------------------------------------
    def run(self, word: Iterable[str]) -> Execution:
        """Detailed execution of ``word``: the configuration after each letter.

        ``str(execution)`` reads ``q0 → q1 → q2 → accept`` for a DFA and
        ``{q0} → {q0,q1} → accept`` for an NFA (sets of active states); a
        blocked run ends with ``✗``.

        The simulation follows the definition: start from the epsilon closure
        of the initial state; for each letter, move every active state along
        the edges labelled by it, then take the epsilon closure. The word is
        accepted when it is entirely read and a final state is active.

        Parameters
        ----------
        word : str or iterable of symbols
            The word to read.

        Raises
        ------
        ValueError
            If a letter is not in the alphabet.

        Complexity
        ----------
        O(|word| * (|Q| + |E|)).
        """
        self._require_symbol_labels("run")
        letters = self._check_word(word)
        closure = self._closure_function()
        moves = self._moves()
        current = closure([self.initial_state])
        configurations = [current]
        blocked_at = None
        for position, letter in enumerate(letters):
            reached = set()
            for state in current:
                reached |= moves.get((state, letter), frozenset())
            current = closure(reached)
            if not current:
                blocked_at = position
                configurations.append(current)
                break
            configurations.append(current)
        accepted = blocked_at is None and bool(configurations[-1] & self._final_states())
        deterministic = self.is_deterministic()
        if accepted:
            path = self._accepting_path(letters)
        elif deterministic:
            path = tuple(next(iter(c)) for c in configurations if c)
        else:
            path = ()
        return Execution(
            word="".join(letters),
            configurations=tuple(configurations),
            accepted=accepted,
            blocked_at=blocked_at,
            path=path,
            deterministic=deterministic,
        )

    # ------------------------------------------------------------------
    # HTML animation
    # ------------------------------------------------------------------
    def _animation_data(self) -> dict:
        """The automaton as plain data for the JavaScript of the page."""
        ids = self._state_ids()
        return {
            "states": [
                {"id": f"n{number}", "label": _pretty(state)}
                for state, number in sorted(ids.items(), key=lambda item: item[1])
            ],
            "edges": [
                [f"n{ids[source]}", "" if self._is_epsilon(symbol) else symbol, f"n{ids[target]}"]
                for source, target, symbol in sorted(self._edges(), key=canon_repr)
            ],
            "initial": f"n{ids[self.initial_state]}",
            "finals": sorted(f"n{ids[state]}" for state in self._final_states()),
            "alphabet": sorted(self.input_symbols),
        }

    def _animation_svg(self, engine: str) -> str:
        """SVG of the automaton for the page (Graphviz output cleaned, or built-in)."""
        if engine not in ("auto", "graphviz", "builtin"):
            raise ValueError(f"unknown engine {engine!r}: use 'auto', 'graphviz' or 'builtin'")
        if engine != "builtin":
            try:
                text = run_graphviz(self.dot(), "svg").decode("utf-8")
            except RuntimeError:
                if engine == "graphviz":
                    raise
            else:
                return text[text.index("<svg"):]       # drop the XML prolog and DOCTYPE
        return automaton_svg(self, _pretty)

    def animate(
        self,
        word: str = "",
        path: Optional[str] = None,
        title: Optional[str] = None,
        engine: str = "auto",
    ) -> str:
        """Interactive HTML simulator of the automaton (one self-contained page).

        The page shows the drawing of the automaton and lets the user type a
        word, then run it with the buttons *Previous / Next / Play*: the
        current state(s) are highlighted, the visited states are shaded, the
        transition just used is coloured, and the verdict (accepted or
        rejected, and why) is displayed at the end. For an NFA the set of
        active states is shown, epsilon closures included. The page works
        offline: open the file in any browser.

        Parameters
        ----------
        word : str, optional
            Word loaded when the page opens (the user can change it).
        path : str or Path, optional
            If given, the page is also written to this file.
        title : str, optional
            Title of the page (default: "Simulateur d'automate").
        engine : {"auto", "graphviz", "builtin"}
            Drawing of the automaton: Graphviz if installed (``"auto"``), or
            the pure-Python drawing, which needs no external program.

        Returns
        -------
        str
            The HTML source of the page.

        Raises
        ------
        ValueError
            If ``word`` uses a symbol outside the alphabet.

        Complexity
        ----------
        O(|Q| + |E| log |E|) (plus the time of Graphviz).
        """
        self._require_symbol_labels("animate")
        self._check_word(word)
        data = json.dumps(self._animation_data(), ensure_ascii=False).replace("</", "<\\/")
        values = {
            "TITLE": escape(title or "Simulateur d'automate"),
            "WORD": escape(word, quote=True),
            "SVG": self._animation_svg(engine),
            "DATA": data,
        }
        # one pass, so that a state called "__DATA__" cannot be substituted twice
        page = re.sub(r"__(TITLE|WORD|SVG|DATA)__", lambda match: values[match.group(1)], PAGE_TEMPLATE)
        if path is not None:
            Path(path).write_text(page, encoding="utf-8")
        return page
