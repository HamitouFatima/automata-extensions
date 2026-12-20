"""Conversion mixin: transformations that build a new automaton or a regex."""

from ..._order import canon_repr

EPSILON = "ε"          # empty word in the regexes we produce
EMPTY = "∅"            # empty language
SPECIAL = set("|*+?()") | {EPSILON, EMPTY}


# ----------------------------------------------------------------------
# Tiny regex algebra (strings). None stands for the empty language.
# Syntax: symbols, "|" union, "*" star, juxtaposition = concatenation.
# ----------------------------------------------------------------------
def _is_atomic(text):
    """True for a single character or a fully parenthesised expression."""
    if len(text) == 1:
        return True
    if text[0] != "(":
        return False
    depth = 0
    for position, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return position == len(text) - 1
    return False


def _has_top_level_union(text):
    """True if ``text`` contains a ``|`` outside any parentheses."""
    depth = 0
    for char in text:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "|" and depth == 0:
            return True
    return False


def _is_star(text):
    return text.endswith("*") and _is_atomic(text[:-1])


def _union(left, right):
    """Union of two regexes, with the obvious simplifications."""
    if left is None:
        return right
    if right is None:
        return left
    if left == right:
        return left
    if left == EPSILON and _is_star(right):
        return right
    if right == EPSILON and _is_star(left):
        return left
    return left + "|" + right


def _concat(left, right):
    """Concatenation of two regexes (epsilon is neutral, the empty language absorbs)."""
    if left is None or right is None:
        return None
    if left == EPSILON:
        return right
    if right == EPSILON:
        return left
    if _has_top_level_union(left):
        left = "(" + left + ")"
    if _has_top_level_union(right):
        right = "(" + right + ")"
    return left + right


def _star(text):
    """Kleene star (the star of the empty language or of epsilon is epsilon)."""
    if text is None or text == EPSILON:
        return EPSILON
    if _is_star(text):
        return text
    return (text if _is_atomic(text) else "(" + text + ")") + "*"


def _eliminate(labels, state):
    """Remove ``state`` from a generalised automaton given by its edge labels.

    For every path p -> state -> r, the new label of (p, r) is
    ``label(p, r) | label(p, state) label(state, state)* label(state, r)``.
    """
    middle = _star(labels.get((state, state)))
    incoming = [(p, text) for (p, q), text in labels.items() if q == state and p != state]
    outgoing = [(r, text) for (q, r), text in labels.items() if q == state and r != state]
    result = {key: text for key, text in labels.items() if state not in key}
    for source, text_in in incoming:
        for target, text_out in outgoing:
            via = _concat(_concat(text_in, middle), text_out)
            result[(source, target)] = _union(result.get((source, target)), via)
    return result


class ConversionMixin:
    """Completion, determinisation, epsilon removal, mirror. No state, no ``__init__``."""

    __slots__ = ()

    def _fresh_state(self, base: str = "sink"):
        """A state name that is not already used (``sink``, ``sink_1``, ...)."""
        candidate, number = base, 0
        while candidate in self.states:
            number += 1
            candidate = f"{base}_{number}"
        return candidate

    def complete(self):
        """New complete automaton (a sink state absorbs the missing transitions).

        If the automaton is already complete it is returned as is (automata
        are immutable, so sharing it is safe). The language is unchanged.

        Complexity
        ----------
        O(|Q| * |Sigma| + |E|).
        """
        self._require_symbol_labels("complete")
        if self.is_complete():
            return self
        return self._build_completed(self._fresh_state("sink"))

    def _build_completed(self, sink):
        """Build the completed automaton (specialised in DFA and NFA)."""
        raise NotImplementedError(
            f"{type(self).__name__} does not implement completion yet"
        )

    # ------------------------------------------------------------------
    # 35. Determinisation
    # ------------------------------------------------------------------
    def determinize(self):
        """Equivalent complete DFA built by the subset construction.

        Only the accessible subsets are built; the states of the result are
        frozensets of original states (the empty set acts as the sink).
        A DFA is returned as is.

        Complexity
        ----------
        O(2^|Q| * |Sigma| * |Q|) in the worst case (exponential blow-up).

        References
        ----------
        Rabin & Scott (1959); Hopcroft, Motwani & Ullman.
        """
        self._require_symbol_labels("determinize")
        return self._build_determinized()

    def _build_determinized(self):
        """Subset construction (specialised in NFA, identity for DFA)."""
        raise NotImplementedError(
            f"{type(self).__name__} does not implement determinisation yet"
        )

    # ------------------------------------------------------------------
    # 37. Epsilon-transition removal
    # ------------------------------------------------------------------
    def remove_epsilon_transitions(self):
        """Equivalent automaton without epsilon transitions (same states).

        For every state q and symbol a: delta'(q, a) = delta(closure(q), a).
        A state becomes final if its closure contains a final state.
        An automaton without epsilon edge is returned as is.

        Complexity
        ----------
        O(|Q|^2 * |Sigma|) in practice, O(|Q|^3 * |Sigma|) in the worst case.
        """
        self._require_symbol_labels("remove_epsilon_transitions")
        if not any(self._is_epsilon(label) for _s, _t, label in self._edges()):
            return self
        return self._build_without_epsilon()

    def _build_without_epsilon(self):
        """Build the automaton without epsilon edges (specialised in NFA)."""
        raise NotImplementedError(
            f"{type(self).__name__} does not implement epsilon removal yet"
        )

    # ------------------------------------------------------------------
    # 36. Mirror (reverse)
    # ------------------------------------------------------------------
    def reverse(self):
        """NFA recognising the mirror language (words read backwards).

        Every edge is reversed and initial/final roles are swapped. Since an
        automaton has a single initial state, a fresh initial state
        (``start``) is added with epsilon edges to the former final states.
        The result is always an ExtendedNFA.

        Note: this replaces ``NFA.reverse`` of automata-lib if it exists, so
        that DFAs are handled too (same language, same kind of result).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_symbol_labels("reverse")
        from ..nfa import ExtendedNFA  # imported here: avoids a circular import

        start = self._fresh_state("start")
        moves = {state: {} for state in self.states}
        for source, target, symbol in self._edges():
            moves[target].setdefault(symbol, set()).add(source)
        transitions = {
            state: {symbol: frozenset(found) for symbol, found in row.items()}
            for state, row in moves.items()
        }
        finals = self._final_states()
        transitions[start] = {"": finals} if finals else {}
        return ExtendedNFA(
            states=frozenset(self.states) | {start},
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=start,
            final_states=self._initial_states(),
        )

    # ------------------------------------------------------------------
    # 39. State elimination (regular expression of the language)
    # ------------------------------------------------------------------
    def _check_regex_alphabet(self) -> None:
        """Symbols must be single characters that are not regex operators."""
        for symbol in self.input_symbols:
            if len(symbol) != 1 or symbol in SPECIAL:
                raise ValueError(
                    f"symbol {symbol!r} cannot be used in a regular expression "
                    f"(single characters other than | * + ? ( ) {EPSILON} {EMPTY} only)"
                )

    def _generalized_labels(self):
        """Normalised automaton: fresh initial/final states, one regex per edge.

        A new initial state has an epsilon edge to the old one, every old final
        state has an epsilon edge to a new final state, and parallel edges are
        merged with ``|``.
        """
        self._require_symbol_labels("state elimination")
        self._check_regex_alphabet()
        start = self._fresh_state("start")
        end = self._fresh_state("end")
        labels = {}
        for source, target, symbol in sorted(self._edges(), key=canon_repr):
            text = EPSILON if self._is_epsilon(symbol) else symbol
            labels[(source, target)] = _union(labels.get((source, target)), text)
        labels[(start, self.initial_state)] = EPSILON
        for final in self._final_states():
            labels[(final, end)] = EPSILON
        return start, end, labels

    def _elimination_order(self, order):
        """The order in which states are removed (default: sorted by repr)."""
        if order is None:
            return sorted(self.states, key=canon_repr)
        order = list(order)
        if len(order) != len(set(order)) or set(order) != set(self.states):
            raise ValueError("order must list every state exactly once")
        return order

    def _run_elimination(self, order):
        """Eliminate the states one by one; return (start, end, steps, labels)."""
        start, end, labels = self._generalized_labels()
        steps = []
        for state in self._elimination_order(order):
            labels = _eliminate(labels, state)
            steps.append((state, tuple(sorted(labels.items(), key=canon_repr))))
        return start, end, tuple(steps), labels

    def state_elimination_steps(self, order=None):
        """Edge labels of the normalised automaton after each elimination.

        Returns a tuple of ``(eliminated_state, labels)`` where ``labels`` is a
        tuple of ``((source, target), regex)``. The fresh initial and final
        states are named ``start`` and ``end`` (or ``start_1``... if taken).

        Complexity
        ----------
        O(|Q|^3) regex operations (the regexes themselves can grow fast).
        """
        return self._run_elimination(order)[2]

    def to_regex_by_elimination(self, order=None) -> str:
        """Regular expression of the language, by state elimination.

        The automaton is normalised (single initial state without incoming
        edge, single final state without outgoing edge), then every original
        state is removed in turn; the label left between the new initial and
        final states is the answer. ``"∅"`` is returned for the empty language
        and ``"ε"`` stands for the empty word. Syntax: ``|`` union, ``*`` star,
        juxtaposition for concatenation.

        Parameters
        ----------
        order : iterable of states, optional
            Elimination order (default: sorted by ``repr``). The language is
            the same for every order, only the size of the regex changes.

        Complexity
        ----------
        O(|Q|^3) regex operations.

        References
        ----------
        Hopcroft, Motwani & Ullman, from automata to regular expressions.
        """
        start, end, _steps, labels = self._run_elimination(order)
        return labels.get((start, end), EMPTY)

    # ------------------------------------------------------------------
    # 54. System of equations solved with Arden's lemma
    # ------------------------------------------------------------------
    def _equation_data(self, order):
        """The linear system of the automaton as (states, coefficients, constants).

        One unknown X_q per state: the language accepted from q. Then
        ``X_q = U (a . X_p) over the edges q -a-> p,  |  (epsilon if q is final)``.
        """
        from ...regex import EMPTY as NOTHING, EPSILON as EMPTY_WORD, Symbol, union

        self._require_symbol_labels("equation system")
        self._check_regex_alphabet()
        states = self._elimination_order(order)
        index = {state: number for number, state in enumerate(states)}
        size = len(states)
        coefficients = [[NOTHING] * size for _ in range(size)]
        finals = self._final_states()
        constants = [EMPTY_WORD if state in finals else NOTHING for state in states]
        for source, target, symbol in self._edges():
            piece = EMPTY_WORD if self._is_epsilon(symbol) else Symbol(symbol)
            row, column = index[source], index[target]
            coefficients[row][column] = union(coefficients[row][column], piece)
        return states, coefficients, constants

    def equation_system(self, order=None):
        """The system of equations of the automaton, as readable strings.

        Returns a tuple like ``('X_q0 = a X_q1', 'X_q1 = b X_q2', 'X_q2 = a X_q2 | ε')``:
        ``X_q`` is the language accepted starting from state q.

        Complexity
        ----------
        O(|Q|^2 + |E|).
        """
        from ...regex import EMPTY as NOTHING, EPSILON as EMPTY_WORD, Union

        states, coefficients, constants = self._equation_data(order)
        equations = []
        for row, state in enumerate(states):
            terms = []
            for column, other in enumerate(states):
                coefficient = coefficients[row][column]
                if coefficient == NOTHING:
                    continue
                text = f"({coefficient})" if isinstance(coefficient, Union) else str(coefficient)
                terms.append(f"X_{other}" if coefficient == EMPTY_WORD else f"{text} X_{other}")
            if constants[row] != NOTHING:
                terms.append(str(constants[row]))
            equations.append(f"X_{state} = " + (" | ".join(terms) if terms else str(NOTHING)))
        return tuple(equations)

    def to_regex_by_equations(self, order=None) -> str:
        """Regular expression of the language, by solving the system of equations.

        Gauss-Jordan elimination where each division is Arden's lemma
        (``X = A X | B`` gives ``X = A* B``). The answer is the value of the
        unknown of the initial state. Same syntax as ``to_regex_by_elimination``.

        Complexity
        ----------
        O(|Q|^3) operations on expressions.

        References
        ----------
        Arden (1961); Hopcroft, Motwani & Ullman.
        """
        from ...regex import solve_system

        states, coefficients, constants = self._equation_data(order)
        solution = solve_system(coefficients, constants)
        return str(solution[states.index(self.initial_state)])

    # ------------------------------------------------------------------
    # Conversions between representations (to_dfa, to_nfa, to_gnfa, to_regex, to_grammar)
    # ------------------------------------------------------------------
    def to_dfa(self):
        """Equivalent complete DFA (an ``ExtendedDFA``): subset construction, or ``self`` for a DFA.

        Complexity
        ----------
        O(2^|Q| * |Sigma| * |Q|) in the worst case; O(1) for a DFA.
        """
        return self.determinize()

    def to_nfa(self):
        """Equivalent NFA (an ``ExtendedNFA``); specialised in each concrete class."""
        raise NotImplementedError(f"{type(self).__name__} does not implement to_nfa yet")

    def to_gnfa(self):
        """Equivalent GNFA (an ``ExtendedGNFA``): ``GNFA.from_nfa`` of the NFA of the automaton.

        Complexity
        ----------
        O(|Q| + |E|) plus the cost of ``to_nfa``.
        """
        from ..gnfa import ExtendedGNFA  # imported here: avoids a circular import

        return ExtendedGNFA.from_nfa(self.to_nfa())

    def to_regex(self, method: str = "elimination"):
        """Regular expression of the language, as a ``Regex`` object (see ``automata_extensions.regex``).

        Parameters
        ----------
        method : {"elimination", "equations", "gnfa"}
            * ``"elimination"``: state elimination (``to_regex_by_elimination``);
            * ``"equations"``: system of equations and Arden's lemma
              (``to_regex_by_equations``);
            * ``"gnfa"``: thin wrapper around automata-lib
              (``GNFA.from_nfa(nfa).to_regex()``), whose string is parsed back.

        The three methods give equivalent expressions (not always the same text).

        Raises
        ------
        ValueError
            If ``method`` is unknown, or the alphabet cannot be written in a regex.

        Complexity
        ----------
        O(|Q|^3) operations on expressions.
        """
        from ...regex import EMPTY as NOTHING, EPSILON as EMPTY_WORD, parse

        if method == "elimination":
            return parse(self.to_regex_by_elimination())
        if method == "equations":
            return parse(self.to_regex_by_equations())
        if method == "gnfa":
            self._require_symbol_labels("to_regex")
            self._check_regex_alphabet()
            text = self.to_gnfa()._library_regex()
            if text is None:                      # automata-lib: None = empty language
                return NOTHING
            return parse(text) if text else EMPTY_WORD   # "" = empty word
        raise ValueError(f"unknown method {method!r}: use 'elimination', 'equations' or 'gnfa'")

    def to_grammar(self):
        """Right-linear regular grammar of the language (alias of ``to_right_grammar``)."""
        return self.to_right_grammar()
