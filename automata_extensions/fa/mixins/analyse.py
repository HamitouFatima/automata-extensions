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

from ..._order import canon_repr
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


def _build_adjacency(nodes, pairs, reverse: bool = False) -> Adjacency:
    """Adjacency lists from (source, target) pairs; successors sorted by repr."""
    neighbours: Dict[State, set] = {node: set() for node in nodes}
    for source, target in pairs:
        if reverse:
            neighbours[target].add(source)
        else:
            neighbours[source].add(target)
    return {
        node: tuple(sorted(found, key=canon_repr)) for node, found in neighbours.items()
    }


def _tarjan(adjacency: Adjacency) -> Tuple[FrozenSet[State], ...]:
    """Tarjan's algorithm: strongly connected components with a single DFS.

    ``index`` is the discovery number of a vertex, ``low`` the smallest
    discovery number reachable from its DFS subtree. A vertex with
    ``low == index`` is the root of a component, which is popped off the stack.
    """
    index: Dict[State, int] = {}
    low: Dict[State, int] = {}
    on_stack = set()
    stack: List[State] = []
    components: List[FrozenSet[State]] = []

    def connect(vertex: State) -> None:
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

    for vertex in sorted(adjacency, key=canon_repr):
        if vertex not in index:
            connect(vertex)
    return tuple(components)


def _has_cycle(adjacency: Adjacency, starts: Iterable[State]) -> bool:
    """DFS with colours: an edge to a state still in progress closes a cycle."""
    colour: Dict[State, int] = {}  # 1 = in progress (grey), 2 = finished (black)

    def visit(vertex: State) -> bool:
        colour[vertex] = 1
        for neighbour in adjacency[vertex]:
            found = colour.get(neighbour)
            if found == 1:
                return True
            if found is None and visit(neighbour):
                return True
        colour[vertex] = 2
        return False

    return any(visit(start) for start in starts if start not in colour)


class AnalyseMixin:
    """Traversals, accessibility, trimming. No state, no ``__init__``."""

    __slots__ = ()

    #: False for GNFA, whose edge labels are regular expressions, not symbols.
    _labels_are_symbols = True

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
        pairs = ((source, target) for source, target, _symbol in self._edges())
        return _build_adjacency(self.states, pairs, reverse)

    def _require_symbol_labels(self, name: str) -> None:
        """Raise NotImplementedError for automata whose labels are not symbols."""
        if not self._labels_are_symbols:
            raise NotImplementedError(
                f"{name}() is not supported for {type(self).__name__}: "
                "edge labels are regular expressions, not symbols"
            )

    def _is_epsilon(self, symbol: object) -> bool:
        """True if ``symbol`` labels an epsilon edge (overridden for NFA)."""
        return False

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
        finals = sorted(self._final_states(), key=canon_repr)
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
            raise ValueError(f"unknown states: {sorted(unknown, key=canon_repr)!r}")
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

    # ------------------------------------------------------------------
    # 10. Strongly connected components
    # ------------------------------------------------------------------

    def strongly_connected_components(self) -> FrozenSet[FrozenSet[State]]:
        """Strongly connected components (Tarjan), including singletons.

        Returns
        -------
        frozenset of frozenset
            A partition of the states: two states are in the same component
            iff each one is reachable from the other.

        Complexity
        ----------
        O(|Q| + |E| log |E|). Recursive (depth up to |Q|).

        References
        ----------
        Tarjan (1972), Depth-first search and linear graph algorithms.
        """
        return frozenset(_tarjan(self._adjacency()))

    # ------------------------------------------------------------------
    # 11, 12. Cycles
    # ------------------------------------------------------------------
    def has_cycle(self) -> bool:
        """True if the transition graph contains a cycle (epsilon edges included).

        A back edge found during a DFS closes a cycle; a self-loop is a cycle.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return _has_cycle(self._adjacency(), sorted(self.states, key=canon_repr))

    def has_cycle_from(self, state: State) -> bool:
        """True if a cycle exists in the part of the graph reachable from ``state``."""
        return _has_cycle(self._adjacency(), (self._check_state(state),))

    # ------------------------------------------------------------------
    # 13, 14. Empty / infinite language
    # ------------------------------------------------------------------
    def is_empty(self) -> bool:
        """True if the language is empty (no accessible state is final).

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return not (self.accessible_states() & self._final_states())

    def is_infinite(self) -> bool:
        """True if the language is infinite.

        The language is infinite iff a cycle made of *useful* states contains
        at least one non-epsilon edge. (A cycle of epsilon edges alone does not
        make the language infinite.) Implemented by looking for an edge inside a
        strongly connected component of the trimmed graph.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        self._require_symbol_labels("is_infinite")
        useful = self.useful_states()
        edges = [
            (source, target, symbol)
            for source, target, symbol in self._edges()
            if source in useful and target in useful
        ]
        adjacency = _build_adjacency(useful, ((s, t) for s, t, _ in edges))
        component_of = {
            state: number
            for number, component in enumerate(_tarjan(adjacency))
            for state in component
        }
        return any(
            component_of[source] == component_of[target]
            and not self._is_epsilon(symbol)
            for source, target, symbol in edges
        )

    def is_finite(self) -> bool:
        """True if the language is finite (negation of ``is_infinite``)."""
        return not self.is_infinite()

    # ------------------------------------------------------------------
    # 18. Predecessors
    # ------------------------------------------------------------------
    def direct_predecessors(self, state: State) -> FrozenSet[State]:
        """States having a direct transition to ``state`` (one step backwards).

        Named ``direct_predecessors`` because ``DFA.predecessors`` already
        exists in automata-lib (it returns a generator, not a set).

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return frozenset(self._adjacency(reverse=True)[self._check_state(state)])

    def ancestors(self, state: State) -> FrozenSet[State]:
        """States from which ``state`` is reachable (itself included).

        Traversal of the reversed graph.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return frozenset(
            _bfs(self._adjacency(reverse=True), (self._check_state(state),))
        )

    # ------------------------------------------------------------------
    # 20. Completeness test
    # ------------------------------------------------------------------
    def _missing_transitions(self) -> FrozenSet[Tuple[State, object]]:
        """Pairs (state, symbol) with no outgoing transition."""
        present = {(source, symbol) for source, _target, symbol in self._edges()}
        return frozenset(
            (state, symbol)
            for state in self.states
            for symbol in self.input_symbols
            if (state, symbol) not in present
        )

    def is_complete(self) -> bool:
        """True if every state has a transition for every input symbol.

        Complexity
        ----------
        O(|Q| * |Sigma| + |E|).
        """
        self._require_symbol_labels("is_complete")
        return not self._missing_transitions()

    # ------------------------------------------------------------------
    # 15, 16. Recognition and execution trace
    # ------------------------------------------------------------------
    def accepts(self, word: str) -> bool:
        """True if the automaton accepts ``word`` (wrapper of ``accepts_input``)."""
        return self.accepts_input(word)

    def trace(self, word: str) -> Tuple[object, ...]:
        """Configurations visited while reading ``word``.

        Returns the initial configuration followed by one per symbol read:
        a state for a DFA, a frozenset of active states for an NFA. If the
        automaton gets blocked or rejects, the trace stops where it stopped.

        Complexity
        ----------
        O(|word|) steps (each step costs |Q| at most for an NFA).
        """
        # imported here so the graph algorithms above do not need automata-lib
        from automata.base.exceptions import RejectionException

        steps: List[object] = []
        try:
            for configuration in self.read_input_stepwise(word):
                if configuration is None:  # partial DFA: no transition, blocked
                    break
                steps.append(configuration)
        except RejectionException:
            pass
        return tuple(steps)

    # ------------------------------------------------------------------
    # 33, 34. Determinism and epsilon-closure
    # ------------------------------------------------------------------
    def is_deterministic(self) -> bool:
        """True if there is no epsilon edge and at most one edge per (state, symbol).

        A partial DFA is deterministic. (The single initial state is already
        guaranteed by automata-lib.)

        Complexity
        ----------
        O(|E|).
        """
        self._require_symbol_labels("is_deterministic")
        seen = set()
        for source, _target, symbol in self._edges():
            if self._is_epsilon(symbol) or (source, symbol) in seen:
                return False
            seen.add((source, symbol))
        return True

    def _epsilon_adjacency(self) -> Adjacency:
        """Adjacency lists restricted to the epsilon edges."""
        pairs = (
            (source, target)
            for source, target, symbol in self._edges()
            if self._is_epsilon(symbol)
        )
        return _build_adjacency(self.states, pairs)

    def _closure_function(self):
        """A function computing epsilon-closures; the adjacency is built once."""
        adjacency = self._epsilon_adjacency()

        def closure(states: Iterable[State]) -> FrozenSet[State]:
            return frozenset(_bfs(adjacency, sorted(states, key=canon_repr)))

        return closure

    def epsilon_closure(self, state: State) -> FrozenSet[State]:
        """States reachable from ``state`` using epsilon edges only (itself included).

        Complexity
        ----------
        O(|Q| + |E|).

        References
        ----------
        Hopcroft, Motwani & Ullman, epsilon-closure.
        """
        self._require_symbol_labels("epsilon_closure")
        return self._closure_function()([self._check_state(state)])

    def epsilon_closure_of_set(self, states: Iterable[State]) -> FrozenSet[State]:
        """Epsilon-closure of a set of states (union of the closures).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_symbol_labels("epsilon_closure_of_set")
        checked = [self._check_state(state) for state in states]
        return self._closure_function()(checked)

    # ------------------------------------------------------------------
    # Shortest accepted word (counter-examples)
    # ------------------------------------------------------------------
    def shortest_word(self) -> Optional[str]:
        """Shortest word accepted by the automaton, or None if the language is empty.

        The empty word is returned as ``""`` (not None). Epsilon edges cost 0
        and symbol edges cost 1 (0-1 breadth-first search), so the result is
        really the shortest word, not the shortest path.

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        self._require_symbol_labels("shortest_word")
        outgoing: Dict[State, list] = {state: [] for state in self.states}
        for source, target, label in self._edges():
            outgoing[source].append((target, label))
        for edges in outgoing.values():
            edges.sort(key=lambda edge: (canon_repr(edge[1]), canon_repr(edge[0])))
        start = self.initial_state
        best = {start: 0}
        parent = {}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for target, label in outgoing[current]:
                cost = 0 if self._is_epsilon(label) else 1
                if target not in best or best[target] > best[current] + cost:
                    best[target] = best[current] + cost
                    parent[target] = (current, label)
                    if cost == 0:
                        queue.appendleft(target)
                    else:
                        queue.append(target)
        reachable_finals = [s for s in self._final_states() if s in best]
        if not reachable_finals:
            return None
        node = min(reachable_finals, key=lambda s: (best[s], canon_repr(s)))
        letters = []
        while node != start:
            node, label = parent[node]
            if not self._is_epsilon(label):
                letters.append(label)
        return "".join(reversed(letters))
