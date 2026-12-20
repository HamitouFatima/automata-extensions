"""Minimisation mixin: distinguishable states, Myhill-Nerode classes, minimisation.

The algorithms here work on a *deterministic and complete* version of the
automaton, obtained by ``_deterministic_complete`` (determinisation if
needed, then addition of a sink state).
"""

from ..._order import canon_repr
from collections import deque
from typing import FrozenSet, Hashable

from .analyse import _bfs, _build_adjacency

State = Hashable


def _marked_pairs(automaton) -> FrozenSet[FrozenSet[State]]:
    """Table-filling algorithm on a complete deterministic automaton.

    A pair {p, q} is marked (distinguishable) when exactly one of p, q is
    final, or when some letter leads to an already marked pair. We repeat
    until nothing changes (iterative refinement of the pairs).
    """
    states = sorted(automaton.states, key=canon_repr)
    symbols = sorted(automaton.input_symbols, key=canon_repr)
    table = {(source, symbol): target for source, target, symbol in automaton._edges()}
    finals = automaton._final_states()
    pairs = [
        frozenset((first, second))
        for position, first in enumerate(states)
        for second in states[position + 1:]
    ]
    marked = {pair for pair in pairs if len({state in finals for state in pair}) == 2}
    changed = True
    while changed:
        changed = False
        for pair in pairs:
            if pair in marked:
                continue
            first, second = sorted(pair, key=canon_repr)
            if any(
                frozenset((table[(first, symbol)], table[(second, symbol)])) in marked
                for symbol in symbols
            ):
                marked.add(pair)
                changed = True
    return frozenset(marked)


def _nerode_blocks(automaton) -> FrozenSet[FrozenSet[State]]:
    """Moore's partition refinement on a complete deterministic automaton.

    Start from {final states, other states}. Two states stay together only
    if, for every letter, their successors are in the same block. The
    partition is stable when a round does not split any block.
    """
    states = sorted(automaton.states, key=canon_repr)
    symbols = sorted(automaton.input_symbols, key=canon_repr)
    table = {(source, symbol): target for source, target, symbol in automaton._edges()}
    finals = automaton._final_states()
    block = {state: int(state in finals) for state in states}
    while True:
        signature = {
            state: (block[state], tuple(block[table[(state, symbol)]] for symbol in symbols))
            for state in states
        }
        numbering = {sig: number for number, sig in enumerate(sorted(set(signature.values())))}
        if len(numbering) == len(set(block.values())):
            break
        block = {state: numbering[signature[state]] for state in states}
    groups = {}
    for state in states:
        groups.setdefault(block[state], set()).add(state)
    return frozenset(frozenset(group) for group in groups.values())


class MinimisationMixin:
    """Prefix-closed languages, distinguishability, minimisation. No state."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------
    def _deterministic(self):
        """This automaton if it is deterministic, otherwise its determinisation."""
        self._require_symbol_labels("minimisation algorithms")
        return self if self.is_deterministic() else self.determinize()

    def _deterministic_complete(self):
        """A deterministic and complete automaton with the same language."""
        return self._deterministic().complete()

    # ------------------------------------------------------------------
    # 27, 28. Prefix-closed languages
    # ------------------------------------------------------------------
    def is_prefix_closed(self) -> bool:
        """True if every prefix of an accepted word is accepted.

        On a deterministic automaton: every useful state is final. (The empty
        language is prefix-closed, vacuously.)

        Complexity
        ----------
        O(|Q| + |E| log |E|) for a DFA (exponential for an NFA: determinisation).
        """
        dfa = self._deterministic()
        return dfa.useful_states() <= dfa._final_states()

    def largest_prefix_closed_sublanguage(self):
        """Automaton of the largest prefix-closed sublanguage.

        It is the set of words all of whose prefixes are accepted. We keep
        only the states reachable from the initial state through final
        states, i.e. we delete every transition that leaves a final state
        for a non-final one. If the initial state is not final (the empty
        word is rejected) the sublanguage is empty.

        Complexity
        ----------
        O(|Q| + |E| log |E|) for a DFA.
        """
        dfa = self._deterministic()
        initial = dfa.initial_state
        finals = dfa._final_states()
        if initial not in finals:
            return dfa.induced_subautomaton({initial})
        only_finals = dfa.induced_subautomaton(finals)
        return only_finals.induced_subautomaton(only_finals.accessible_states())

    # ------------------------------------------------------------------
    # 29. Distinguishable states
    # ------------------------------------------------------------------
    def distinguishable_pairs(self) -> FrozenSet[FrozenSet[State]]:
        """Pairs {p, q} of distinguishable states (table-filling algorithm).

        Two states are distinguishable if some word leads one of them to a
        final state but not the other. The computation is made on the
        deterministic complete version of the automaton, so the pairs may
        involve the added sink state.

        Complexity
        ----------
        O(|Q|^4 * |Sigma|) worst case (naive iterative refinement, on purpose).

        References
        ----------
        Hopcroft, Motwani & Ullman, table-filling algorithm.
        """
        return _marked_pairs(self._deterministic_complete())

    # ------------------------------------------------------------------
    # 30. Myhill-Nerode classes of states
    # ------------------------------------------------------------------
    def nerode_classes(self) -> FrozenSet[FrozenSet[State]]:
        """Partition of the states into classes of equivalent states.

        Two states are equivalent when no word distinguishes them. Computed
        by Moore's partition refinement on the deterministic complete
        version of the automaton.

        Complexity
        ----------
        O(|Q|^2 * |Sigma|) (at most |Q| rounds of O(|Q| * |Sigma|)).

        References
        ----------
        Moore (1956); Hopcroft, Motwani & Ullman.
        """
        return _nerode_blocks(self._deterministic_complete())

    # ------------------------------------------------------------------
    # 31. Is the automaton minimal?
    # ------------------------------------------------------------------
    def is_minimal(self) -> bool:
        """True if the (completed) DFA is minimal.

        Minimal means: every state is accessible and every class of
        equivalent states contains exactly one state. A partial DFA is judged
        through its completion (the sink counts as a state).

        Raises
        ------
        NotImplementedError
            If the automaton is not deterministic.

        Complexity
        ----------
        O(|Q|^2 * |Sigma|).
        """
        self._require_symbol_labels("is_minimal")
        if not self.is_deterministic():
            raise NotImplementedError("is_minimal needs a deterministic automaton")
        dfa = self.complete()
        if dfa.accessible_states() != frozenset(dfa.states):
            return False
        return all(len(block) == 1 for block in _nerode_blocks(dfa))

    # ------------------------------------------------------------------
    # 32. Minimisation
    # ------------------------------------------------------------------
    def minimize(self):
        """Minimal complete DFA recognising the same language.

        Steps: (1) determinise if needed, (2) complete, (3) keep the
        accessible states, (4) merge equivalent states. The states of the
        result are frozensets of the merged states. The minimal DFA is unique
        up to renaming (see ``is_isomorphic``).

        Complexity
        ----------
        O(|Q|^2 * |Sigma|) for a DFA (plus determinisation for an NFA).

        References
        ----------
        Hopcroft, Motwani & Ullman; Moore (1956).
        """
        from ..dfa import ExtendedDFA  # imported here: avoids a circular import

        complete = self._deterministic_complete()
        dfa = complete.induced_subautomaton(complete.accessible_states())
        classes = _nerode_blocks(dfa)
        block_of = {state: block for block in classes for state in block}
        table = {(s, a): t for s, t, a in dfa._edges()}
        symbols = sorted(dfa.input_symbols, key=canon_repr)
        finals = dfa._final_states()
        transitions = {}
        for block in classes:
            representative = min(block, key=canon_repr)
            transitions[block] = {
                symbol: block_of[table[(representative, symbol)]] for symbol in symbols
            }
        return ExtendedDFA(
            states=classes,
            input_symbols=dfa.input_symbols,
            transitions=transitions,
            initial_state=block_of[dfa.initial_state],
            final_states=frozenset(b for b in classes if min(b, key=canon_repr) in finals),
        )

    # ------------------------------------------------------------------
    # 50. Brzozowski's algorithm
    # ------------------------------------------------------------------
    def _determinized_reverse(self):
        """Determinisation of the mirror automaton, computed directly.

        The mirror automaton has *several* initial states (the final states of
        ``self``) and one final state (the initial state of ``self``). The
        subset construction starts from the set of the former. We do not call
        ``reverse().determinize()`` because the fresh ``start`` state added by
        ``reverse`` would end up inside the first subset and prevent that
        subset from being merged with its twins: Brzozowski's result would
        then have one state too many.
        """
        from ..dfa import ExtendedDFA  # imported here: avoids a circular import

        self._require_symbol_labels("brzozowski_minimize")
        moves = {}
        epsilon_pairs = []
        for source, target, symbol in self._edges():
            if self._is_epsilon(symbol):
                epsilon_pairs.append((source, target))
            else:
                moves.setdefault((target, symbol), set()).add(source)  # edge reversed
        epsilon_back = _build_adjacency(self.states, epsilon_pairs, reverse=True)

        def closure(states):
            return frozenset(_bfs(epsilon_back, sorted(states, key=canon_repr)))

        symbols = sorted(self.input_symbols, key=canon_repr)
        start = closure(self._final_states())
        seen = {start}
        pending = deque([start])
        transitions = {}
        while pending:
            subset = pending.popleft()
            row = {}
            for symbol in symbols:
                reached = set()
                for state in subset:
                    reached |= moves.get((state, symbol), set())
                following = closure(reached)
                row[symbol] = following
                if following not in seen:
                    seen.add(following)
                    pending.append(following)
            transitions[subset] = row
        return ExtendedDFA(
            states=frozenset(seen),
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=start,
            final_states=frozenset(s for s in seen if self.initial_state in s),
        )

    def brzozowski_minimize(self):
        """Minimal complete DFA by Brzozowski's double reversal.

        Mirror, determinise, mirror, determinise. After the first round the
        automaton is deterministic and accessible; its mirror is
        co-deterministic, and determinising it gives the minimal DFA. The
        result is the same (up to renaming) as ``minimize``, by a completely
        different route.

        Complexity
        ----------
        Exponential in the worst case (two determinisations); often fast.

        References
        ----------
        Brzozowski (1962), Canonical regular expressions and minimal state graphs.
        """
        return self._determinized_reverse()._determinized_reverse()
