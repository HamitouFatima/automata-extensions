"""
Analysis mixin: graph algorithms shared by every finite automaton.

These algorithms only use the graph of the automaton (states and labelled
edges) obtained through FA.iter_transitions(). They are written once and
work for ExtendedDFA, ExtendedNFA and ExtendedGNFA.

Conventions
-----------
* No method modifies self: automata are immutable.
* Successors are visited in repr order, so results are reproducible.
* The epsilon edges of an NFA are ordinary edges for accessibility.
"""

from collections import deque
from typing import Dict, FrozenSet, Hashable, Iterable, List, Optional, Tuple


State = Hashable
Adjacency = Dict[State, Tuple[State, ...]]


# ----------------------------------------------------------------------
# Graph algorithms
# ----------------------------------------------------------------------

def _bfs(
    adjacency: Adjacency,
    starts: Iterable[State]
) -> Tuple[State, ...]:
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


def _dfs_iterative(
    adjacency: Adjacency,
    starts: Iterable[State]
) -> Tuple[State, ...]:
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


def _dfs_recursive(
    adjacency: Adjacency,
    starts: Iterable[State]
) -> Tuple[State, ...]:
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


def _build_adjacency(nodes, pairs, reverse=False) -> Adjacency:
    """Build adjacency lists from (source, target) pairs."""

    neighbours: Dict[State, set] = {
        node: set() for node in nodes
    }

    for source, target in pairs:
        if reverse:
            neighbours[target].add(source)
        else:
            neighbours[source].add(target)

    return {
        node: tuple(sorted(found, key=repr))
        for node, found in neighbours.items()
    }


def _tarjan(adjacency: Adjacency) -> Tuple[FrozenSet[State], ...]:
    """Tarjan's algorithm for strongly connected components."""

    index = {}
    low = {}
    on_stack = set()
    stack = []
    components = []

    def connect(vertex):
        index[vertex] = low[vertex] = len(index)

        stack.append(vertex)
        on_stack.add(vertex)

        for neighbour in adjacency[vertex]:

            if neighbour not in index:
                connect(neighbour)
                low[vertex] = min(low[vertex], low[neighbour])

            elif neighbour in on_stack:
                low[vertex] = min(low[vertex], index[neighbour])

        if low[vertex] == index[vertex]:
            members = set()

            while True:
                member = stack.pop()
                on_stack.discard(member)
                members.add(member)

                if member == vertex:
                    break

            components.append(frozenset(members))

    for vertex in sorted(adjacency, key=repr):
        if vertex not in index:
            connect(vertex)

    return tuple(components)


def _has_cycle(
    adjacency: Adjacency,
    starts: Iterable[State]
) -> bool:
    """Detect cycles using DFS colours."""

    colour = {}

    def visit(vertex):
        colour[vertex] = 1

        for neighbour in adjacency[vertex]:
            found = colour.get(neighbour)

            if found == 1:
                return True

            if found is None and visit(neighbour):
                return True

        colour[vertex] = 2
        return False

    return any(
        visit(start)
        for start in starts
        if start not in colour
    )


# ----------------------------------------------------------------------
# AnalyseMixin
# ----------------------------------------------------------------------

class AnalyseMixin:
    """Traversals, accessibility, trimming and graph analysis."""

    __slots__ = ()

    # True for automata whose transition labels are alphabet symbols.
    # ExtendedGNFA must set this attribute to False.
    _labels_are_symbols = True

    def _require_symbol_labels(self, name: str) -> None:
        """Check whether a method can be used with symbol labels."""

        if not self._labels_are_symbols:
            raise NotImplementedError(
                f"{name}() is not supported for {type(self).__name__}"
            )
        
    def _is_epsilon(self, symbol: object) -> bool:
        """Return True if the transition label represents epsilon."""
        return symbol == ""



    # ------------------------------------------------------------------
    # Private primitives
    # ------------------------------------------------------------------

    def _initial_states(self) -> FrozenSet[State]:
        """Return the initial state."""

        return frozenset({self.initial_state})

    def _final_states(self) -> FrozenSet[State]:
        """Return the final states."""

        if hasattr(self, "final_states"):
            return frozenset(self.final_states)

        return frozenset({self.final_state})

    def _edges(self) -> Tuple[Tuple[State, State, object], ...]:
        """Return all edges as (source, target, symbol).

        GNFA transitions with a None label are ignored.
        """

        return tuple(
            (source, target, symbol)
            for source, target, symbol in self.iter_transitions()
            if symbol is not None
        )

    def _adjacency(self, reverse: bool = False) -> Adjacency:
        """Build adjacency lists.

        If reverse=True, build the graph of predecessors instead.
        """

        neighbours: Dict[State, set] = {
            state: set() for state in self.states
        }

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
        """Check that a state belongs to the automaton."""

        if state not in self.states:
            raise ValueError(f"unknown state: {state!r}")

        return state

    def _start(self, start: Optional[State]) -> State:
        """Return the given starting state or the initial state."""

        if start is None:
            return self.initial_state

        return self._check_state(start)

    # ------------------------------------------------------------------
    # 1. Depth-first search
    # ------------------------------------------------------------------

    def dfs_iterative(
        self,
        start: Optional[State] = None
    ) -> Tuple[State, ...]:
        """Depth-first traversal with an explicit stack."""

        return _dfs_iterative(
            self._adjacency(),
            (self._start(start),)
        )

    def dfs_recursive(
        self,
        start: Optional[State] = None
    ) -> Tuple[State, ...]:
        """Depth-first traversal by recursion."""

        return _dfs_recursive(
            self._adjacency(),
            (self._start(start),)
        )

    # ------------------------------------------------------------------
    # 2. Breadth-first search
    # ------------------------------------------------------------------

    def bfs(
        self,
        start: Optional[State] = None
    ) -> Tuple[State, ...]:
        """Breadth-first traversal with a queue."""

        return _bfs(
            self._adjacency(),
            (self._start(start),)
        )

    # ------------------------------------------------------------------
    # 3. Accessibility
    # ------------------------------------------------------------------

    def reachable_from(self, state: State) -> FrozenSet[State]:
        """Return all states reachable from a given state."""

        return frozenset(
            self.bfs(state)
        )

    def accessible_states(self) -> FrozenSet[State]:
        """Return all states reachable from the initial state."""

        return frozenset(
            self.bfs()
        )

    def is_accessible(self, state: State) -> bool:
        """Check whether a state is accessible."""

        return (
            self._check_state(state)
            in self.accessible_states()
        )

    # ------------------------------------------------------------------
    # 4. Co-accessibility
    # ------------------------------------------------------------------

    def coaccessible_states(self) -> FrozenSet[State]:
        """Return states from which a final state can be reached."""

        finals = sorted(
            self._final_states(),
            key=repr
        )

        return frozenset(
            _bfs(
                self._adjacency(reverse=True),
                finals
            )
        )

    def is_coaccessible(self, state: State) -> bool:
        """Check whether a state is co-accessible."""

        return (
            self._check_state(state)
            in self.coaccessible_states()
        )

    # ------------------------------------------------------------------
    # 5. Useful states
    # ------------------------------------------------------------------

    def useful_states(self) -> FrozenSet[State]:
        """Return states that are both accessible and co-accessible."""

        return (
            self.accessible_states()
            & self.coaccessible_states()
        )

    # ------------------------------------------------------------------
    # 6. Trim automaton
    # ------------------------------------------------------------------

    def is_trim(self) -> bool:
        """Check whether every state is useful."""

        return (
            self.useful_states()
            == frozenset(self.states)
        )

    def trim(self) -> "AnalyseMixin":
        """Return a new automaton restricted to its useful states.

        The initial state is always kept, even if the language is empty.
        """

        return self.induced_subautomaton(
            self.useful_states() | self._initial_states()
        )

    # ------------------------------------------------------------------
    # 7. Induced sub-automaton
    # ------------------------------------------------------------------

    def induced_subautomaton(
        self,
        states: Iterable[State]
    ) -> "AnalyseMixin":
        """Build the sub-automaton induced by the given states."""

        keep = frozenset(states)

        unknown = keep - frozenset(self.states)

        if unknown:
            raise ValueError(
                f"unknown states: {sorted(unknown, key=repr)!r}"
            )

        if self.initial_state not in keep:
            raise ValueError(
                "the initial state must belong to the sub-automaton"
            )

        return self._build_induced(keep)

    def _build_induced(
        self,
        keep: FrozenSet[State]
    ) -> "AnalyseMixin":
        """Build the induced automaton.

        This method must be specialised in each concrete class.
        """

        raise NotImplementedError(
            f"{type(self).__name__} does not implement "
            "sub-automaton construction yet"
        )

    # ------------------------------------------------------------------
    # 8. Strongly connected components
    # ------------------------------------------------------------------

    def strongly_connected_components(
        self
    ) -> FrozenSet[FrozenSet[State]]:
        """Return the strongly connected components."""

        return frozenset(
            _tarjan(self._adjacency())
        )

    # ------------------------------------------------------------------
    # 9. Cycle detection
    # ------------------------------------------------------------------

    def has_cycle(self) -> bool:
        """Check whether the automaton's graph contains a cycle."""

        return _has_cycle(
            self._adjacency(),
            sorted(self.states, key=repr)
        )

    def has_cycle_from(self, state: State) -> bool:
        """Check whether a cycle is reachable from a given state."""

        return _has_cycle(
            self._adjacency(),
            (self._check_state(state),)
        )

    # ------------------------------------------------------------------
    # 10. Empty language
    # ------------------------------------------------------------------

    def is_empty(self) -> bool:
        """Check whether the language accepted by the automaton is empty."""

        return not (
            self.accessible_states()
            & self._final_states()
        )

    # ------------------------------------------------------------------
    # 11. Infinite language
    # ------------------------------------------------------------------

    def is_infinite(self) -> bool:
        """Check whether the accepted language is infinite.

        For finite automata, the language is infinite if there is a
        cycle containing at least one non-epsilon transition on a path
        from an initial state to a final state.
        """

        self._require_symbol_labels("is_infinite")

        useful = self.useful_states()

        edges = [
            (source, target, symbol)
            for source, target, symbol in self._edges()
            if source in useful and target in useful
        ]

        adjacency = _build_adjacency(
            useful,
            (
                (source, target)
                for source, target, _symbol in edges
            )
        )

        components = _tarjan(adjacency)

        component_of = {
            state: number
            for number, component in enumerate(components)
            for state in component
        }

        return any(
            component_of[source] == component_of[target]
            and not self._is_epsilon(symbol)
            for source, target, symbol in edges
        )

    def is_finite(self) -> bool:
        """Check whether the accepted language is finite."""

        return not self.is_infinite()

 
    # ------------------------------------------------------------------
    # 13. Ancestors
    # ------------------------------------------------------------------

    def ancestors(self, state: State) -> FrozenSet[State]:
        """Return all states from which the given state is reachable."""

        state = self._check_state(state)

        return frozenset(
            _bfs(
                self._adjacency(reverse=True),
                (state,)
            )
        )
    
    def direct_predecessors(self, state: State) -> FrozenSet[State]:
        """States having a direct transition to ``state`` (one step backwards).

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return frozenset(self._adjacency(reverse=True)[self._check_state(state)])

    # ------------------------------------------------------------------
    # 14. Completeness
    # ------------------------------------------------------------------

    def _missing_transitions(self):
        """Return missing (state, symbol) transitions."""

        present = {
            (source, symbol)
            for source, _target, symbol in self._edges()
        }

        return frozenset(
            (state, symbol)
            for state in self.states
            for symbol in self.input_symbols
            if (state, symbol) not in present
        )

    def is_complete(self) -> bool:
        """Check whether every state has a transition for each symbol."""

        self._require_symbol_labels("is_complete")

        return not self._missing_transitions()

    # ------------------------------------------------------------------
    # 15. Word recognition
    # ------------------------------------------------------------------

    def accepts(self, word: str) -> bool:
        """Check whether the automaton accepts a word."""

        return self.accepts_input(word)

    # ------------------------------------------------------------------
    # 16. Execution trace
    # ------------------------------------------------------------------

    def trace(self, input_str):
        """Return the configurations generated while reading a word.

        If the word is rejected, the trace contains the configurations
        generated before the rejection.
        """

        from automata.base.exceptions import RejectionException

        steps = []

        try:
            for configuration in self.read_input_stepwise(input_str):
                if configuration is None:
                    break
                steps.append(configuration)
        except RejectionException:
            pass

        return tuple(steps)