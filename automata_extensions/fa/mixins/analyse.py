"""Analysis mixin: graph algorithms shared by every finite automaton.

These algorithms only use the *graph* of the automaton (states and labelled
edges) obtained through ``FA.iter_transitions()``.  They are written once and
work for ExtendedDFA, ExtendedNFA and ExtendedGNFA.

Conventions
-----------
* No method modifies ``self``: automata are immutable.
* Successors are visited in ``repr`` order, so results are reproducible.
* The epsilon edges of an NFA are ordinary edges for accessibility.
"""

from collections import deque
from typing import Dict, FrozenSet, Hashable, Iterable, List, Optional, Tuple

State = Hashable
Adjacency = Dict[State, Tuple[State, ...]]


def _bfs(adjacency: Adjacency, starts: Iterable[State]) -> Tuple[State, ...]:
    """Breadth-first traversal (queue); returns states in visiting order."""
    seen = set()
    queue = deque()
    for start in starts:
        if start not in seen:
            seen.add(start)
            queue.append(start)
    order: List[State] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for neighbour in adjacency[current]:
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
    return tuple(order)


def _dfs_iterative(adjacency: Adjacency, starts: Iterable[State]) -> Tuple[State, ...]:
    """Depth-first traversal with an explicit stack (pre-order)."""
    seen = set()
    order: List[State] = []
    stack = list(reversed(list(starts)))
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        order.append(current)
        # reversed: the first successor must be popped first
        stack.extend(reversed(adjacency[current]))
    return tuple(order)


def _dfs_recursive(adjacency: Adjacency, starts: Iterable[State]) -> Tuple[State, ...]:
    """Depth-first traversal by recursion (pre-order)."""
    seen = set()
    order: List[State] = []

    def visit(current: State) -> None:
        seen.add(current)
        order.append(current)
        for neighbour in adjacency[current]:
            if neighbour not in seen:
                visit(neighbour)

    for start in starts:
        if start not in seen:
            visit(start)
    return tuple(order)


class AnalyseMixin:
    """Traversals, accessibility, trimming. No state, no ``__init__``."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # Private primitives (the only place that knows about FA attributes)
    # ------------------------------------------------------------------
    def _initial_states(self) -> FrozenSet[State]:
        """Initial states (a DFA/NFA/GNFA has exactly one)."""
        return frozenset({self.initial_state})

    def _final_states(self) -> FrozenSet[State]:
        """Final states (a GNFA has a single ``final_state``)."""
        if hasattr(self, "final_states"):
            return frozenset(self.final_states)
        return frozenset({self.final_state})

    def _edges(self) -> Tuple[Tuple[State, State, object], ...]:
        """All edges as (source, target, symbol); GNFA ``None`` edges are ignored."""
        return tuple(
            (source, target, symbol)
            for source, target, symbol in self.iter_transitions()
            if symbol is not None
        )

    def _adjacency(self, reverse: bool = False) -> Adjacency:
        """Adjacency lists (successors, or predecessors if ``reverse``)."""
        neighbours: Dict[State, set] = {state: set() for state in self.states}
        for source, target, _symbol in self._edges():
            if reverse:
                neighbours[target].add(source)
            else:
                neighbours[source].add(target)
        return {
            state: tuple(sorted(found, key=repr))
            for state, found in neighbours.items()
        }

    def _check_state(self, state: State) -> State:
        """Return ``state`` or raise ValueError if it is not a state."""
        if state not in self.states:
            raise ValueError(f"unknown state: {state!r}")
        return state

    def _start(self, start: Optional[State]) -> State:
        """``start`` if given (checked), else the initial state."""
        if start is None:
            return self.initial_state
        return self._check_state(start)

    # ------------------------------------------------------------------
    # 1, 2. Traversals
    # ------------------------------------------------------------------
    def dfs_iterative(self, start: Optional[State] = None) -> Tuple[State, ...]:
        """Depth-first traversal with a stack.

        Parameters
        ----------
        start : state, optional
            Starting state (default: the initial state).

        Returns
        -------
        tuple
            States in pre-order visiting order.

        Complexity
        ----------
        O(|Q| + |E| log |E|) (the log comes from sorting successors).

        References
        ----------
        Cormen et al., Introduction to Algorithms, DFS.
        """
        return _dfs_iterative(self._adjacency(), (self._start(start),))

    def dfs_recursive(self, start: Optional[State] = None) -> Tuple[State, ...]:
        """Depth-first traversal by recursion (same order as ``dfs_iterative``).

        Returns
        -------
        tuple
            States in pre-order visiting order.

        Complexity
        ----------
        O(|Q| + |E| log |E|). Recursion depth up to |Q| (Python limit ~1000).
        """
        return _dfs_recursive(self._adjacency(), (self._start(start),))

    def bfs(self, start: Optional[State] = None) -> Tuple[State, ...]:
        """Breadth-first traversal (level by level, with a queue).

        Returns
        -------
        tuple
            States in visiting order.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return _bfs(self._adjacency(), (self._start(start),))

    # ------------------------------------------------------------------
    # 3, 4, 17. Accessibility
    # ------------------------------------------------------------------
    def reachable_from(self, state: State) -> FrozenSet[State]:
        """States reachable from ``state`` (including itself).

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return frozenset(self.bfs(state))

    def accessible_states(self) -> FrozenSet[State]:
        """States reachable from the initial state.

        Complexity
        ----------
        O(|Q| + |E| log |E|).

        References
        ----------
        Hopcroft, Motwani & Ullman.
        """
        return frozenset(self.bfs())

    def is_accessible(self, state: State) -> bool:
        """True if ``state`` is accessible. Raises ValueError if unknown."""
        return self._check_state(state) in self.accessible_states()

    # ------------------------------------------------------------------
    # 5, 6. Co-accessibility
    # ------------------------------------------------------------------
    def coaccessible_states(self) -> FrozenSet[State]:
        """States from which a final state can be reached.

        Traversal of the *reversed* graph starting from all final states.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        finals = sorted(self._final_states(), key=repr)
        return frozenset(_bfs(self._adjacency(reverse=True), finals))

    def is_coaccessible(self, state: State) -> bool:
        """True if ``state`` is co-accessible. Raises ValueError if unknown."""
        return self._check_state(state) in self.coaccessible_states()

    # ------------------------------------------------------------------
    # 7, 8, 9, 19. Useful states, trimming, induced sub-automaton
    # ------------------------------------------------------------------
    def useful_states(self) -> FrozenSet[State]:
        """Accessible AND co-accessible states.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return self.accessible_states() & self.coaccessible_states()

    def is_trim(self) -> bool:
        """True if every state is useful (the automaton is trim).

        Note: an automaton with an empty language is never trim, since its
        initial state is not co-accessible.
        """
        return self.useful_states() == frozenset(self.states)

    def induced_subautomaton(self, states: Iterable[State]) -> "AnalyseMixin":
        """Sub-automaton induced by ``states``.

        Keeps only the given states and the transitions between them.
        The initial state must be among them.

        Raises
        ------
        ValueError
            If a state is unknown or the initial state is missing.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        keep = frozenset(states)
        unknown = keep - frozenset(self.states)
        if unknown:
            raise ValueError(f"unknown states: {sorted(unknown, key=repr)!r}")
        if self.initial_state not in keep:
            raise ValueError("the initial state must belong to the sub-automaton")
        return self._build_induced(keep)

    def _build_induced(self, keep: FrozenSet[State]) -> "AnalyseMixin":
        """Build the induced automaton (specialised in each concrete class)."""
        raise NotImplementedError(
            f"{type(self).__name__} does not implement sub-automaton construction yet"
        )

    def trim(self) -> "AnalyseMixin":
        """New automaton restricted to its useful states.

        Convention: the initial state is always kept, otherwise the result
        would not be a valid automaton. For an empty language the result is
        therefore a single non-final state.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return self.induced_subautomaton(self.useful_states() | self._initial_states())