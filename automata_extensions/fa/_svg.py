"""Pure-Python SVG drawing of an automaton (no Graphviz needed).

The drawing is deliberately simple (layers computed by a breadth-first
search, straight or curved edges): it is the *fallback* used when Graphviz is
not installed, and the page produced by ``animate()`` can use it too.

The SVG structure mimics Graphviz's output: every state is a
``<g class="node">`` whose ``<title>`` is ``n<k>``, and every edge a
``<g class="edge">`` whose ``<title>`` is ``n<i>->n<j>``. The HTML simulator
relies on these titles and therefore works with both engines.
"""

from .._order import canon_repr
import math
from collections import deque
from html import escape
from typing import Dict, List, Tuple

X_STEP = 150.0       # horizontal distance between two layers
Y_STEP = 110.0       # vertical distance between two states of a layer
MARGIN = 60.0
MIN_RADIUS = 24.0


def _radius(label: str) -> float:
    """Radius of the circle of a state, big enough for its label."""
    return max(MIN_RADIUS, 4.2 * len(label) + 12.0)


def _layers(automaton) -> Dict[object, int]:
    """Layer (breadth-first distance from the initial state) of every state.

    States that are not accessible are put in a last extra layer.
    """
    adjacency = automaton._adjacency()
    depth = {automaton.initial_state: 0}
    queue = deque([automaton.initial_state])
    while queue:
        current = queue.popleft()
        for neighbour in adjacency[current]:
            if neighbour not in depth:
                depth[neighbour] = depth[current] + 1
                queue.append(neighbour)
    last = max(depth.values()) + 1
    return {state: depth.get(state, last) for state in automaton.states}


def _edge_path(
    source: Tuple[float, float, float],
    target: Tuple[float, float, float],
    curved: bool,
) -> Tuple[str, Tuple[float, float]]:
    """SVG path (and label position) of an edge between two circles.

    ``source`` and ``target`` are ``(x, y, radius)``. A self-loop is drawn
    above the state; a pair of opposite edges is drawn with a bend so that
    the two arrows do not overlap.
    """
    (x1, y1, r1), (x2, y2, r2) = source, target
    if (x1, y1) == (x2, y2):                                   # self-loop
        path = (
            f"M {x1 - 0.6 * r1:.1f} {y1 - 0.8 * r1:.1f} "
            f"C {x1 - 1.4 * r1:.1f} {y1 - 3.0 * r1:.1f} "
            f"{x1 + 1.4 * r1:.1f} {y1 - 3.0 * r1:.1f} "
            f"{x1 + 0.6 * r1:.1f} {y1 - 0.8 * r1:.1f}"
        )
        return path, (x1, y1 - 2.6 * r1)
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux                                           # unit normal
    bend = 0.0
    if curved:
        bend = 0.22 * length + 8.0
    elif abs(dx) > X_STEP * 1.5 and abs(dy) < 1.0:             # long flat edge: avoid the states in between
        bend = 0.12 * length
    cx, cy = (x1 + x2) / 2 + nx * bend, (y1 + y2) / 2 + ny * bend
    # start and end on the circles, in the direction of the control point
    sx, sy = cx - x1, cy - y1
    ex, ey = cx - x2, cy - y2
    sl, el = math.hypot(sx, sy), math.hypot(ex, ey)
    start = (x1 + sx / sl * r1, y1 + sy / sl * r1)
    end = (x2 + ex / el * (r2 + 2.0), y2 + ey / el * (r2 + 2.0))
    path = f"M {start[0]:.1f} {start[1]:.1f} Q {cx:.1f} {cy:.1f} {end[0]:.1f} {end[1]:.1f}"
    label = (0.25 * start[0] + 0.5 * cx + 0.25 * end[0], 0.25 * start[1] + 0.5 * cy + 0.25 * end[1])
    return path, label


def automaton_svg(automaton, pretty) -> str:
    """Complete SVG document drawing ``automaton`` (needs no external program).

    Parameters
    ----------
    automaton : ExtendedFA
        The automaton to draw.
    pretty : callable
        Function turning a state into its displayed name.

    Complexity
    ----------
    O(|Q| + |E| log |E|).
    """
    ids = automaton._state_ids()
    finals = automaton._final_states()
    layer = _layers(automaton)
    rows: Dict[int, List[object]] = {}
    for state in sorted(automaton.states, key=canon_repr):
        rows.setdefault(layer[state], []).append(state)
    labels = {state: pretty(state) for state in automaton.states}
    centre: Dict[object, Tuple[float, float, float]] = {}
    tallest = max(len(members) for members in rows.values())
    for level, members in rows.items():
        for row, state in enumerate(members):
            y = MARGIN + 2 * MIN_RADIUS + Y_STEP * (row + (tallest - len(members)) / 2)
            centre[state] = (MARGIN + 50.0 + X_STEP * level, y, _radius(labels[state]))

    grouped = automaton._grouped_edges()
    body: List[str] = []
    for (source, target), texts in sorted(grouped.items(), key=lambda i: (ids[i[0][0]], ids[i[0][1]])):
        curved = (target, source) in grouped and source != target
        path, (lx, ly) = _edge_path(centre[source], centre[target], curved)
        body.append(
            f'<g class="edge"><title>n{ids[source]}-&gt;n{ids[target]}</title>'
            f'<path d="{path}" fill="none" stroke="#333" stroke-width="1.6" marker-end="url(#arrow)"/>'
            f'<text x="{lx:.1f}" y="{ly - 5:.1f}" text-anchor="middle" font-size="14" '
            f'font-family="Helvetica, Arial, sans-serif" fill="#111">{escape(", ".join(texts))}</text></g>'
        )
    ix, iy, ir = centre[automaton.initial_state]
    body.append(
        '<g class="edge start"><title>__start-&gt;n%d</title>'
        '<path d="M %.1f %.1f L %.1f %.1f" fill="none" stroke="#333" stroke-width="1.6" '
        'marker-end="url(#arrow)"/></g>' % (ids[automaton.initial_state], ix - ir - 42, iy, ix - ir - 2, iy)
    )
    for state, (x, y, r) in centre.items():
        inner = (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - 5:.1f}" fill="none" stroke="#333" stroke-width="1.4"/>'
            if state in finals else ""
        )
        body.append(
            f'<g class="node"><title>n{ids[state]}</title>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#fff" stroke="#333" stroke-width="1.6"/>'
            f"{inner}"
            f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" font-size="15" '
            f'font-family="Helvetica, Arial, sans-serif" fill="#111">{escape(labels[state])}</text></g>'
        )

    width = max(x + r for x, _, r in centre.values()) + MARGIN
    height = max(y + 3 * r for _, y, r in centre.values()) + MARGIN / 2
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}">'
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" '
        'markerHeight="8" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#333"/>'
        '</marker></defs>'
        '<g class="graph">' + "".join(body) + "</g></svg>\n"
    )
