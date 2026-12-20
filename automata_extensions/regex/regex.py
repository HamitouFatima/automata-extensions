"""Regular expressions as an immutable abstract syntax tree (AST).

Syntax (the same as the one produced by ``to_regex_by_elimination``):
``|`` union, ``*`` star, ``+`` one or more, ``?`` optional, juxtaposition for
concatenation, ``( )`` grouping, ``ε`` the empty word, ``∅`` the empty language.
Symbols are single characters.

Nodes are built through the *smart constructors* ``union``, ``concat`` and
``star``, which keep every expression in a canonical form (union flattened,
sorted and without duplicates, neutral and absorbing elements removed...).
This normalisation is what makes the set of Brzozowski derivatives finite.
"""

from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, Optional, Tuple

OPERATORS = set("|*+?()")
RESERVED = OPERATORS | {"ε", "∅"}
MAX_DERIVATIVES = 5000     # safety net for to_dfa


class Regex:
    """Base class of every regular expression node (immutable and hashable)."""

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------
    def __str__(self) -> str:
        return _render(self)[0]

    def __repr__(self) -> str:
        return f"Regex({str(self)!r})"

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    @staticmethod
    def parse(text: str) -> "Regex":
        """Parse a regular expression (see the module docstring for the syntax)."""
        return parse(text)

    def simplify(self) -> "Regex":
        """The same expression rebuilt in canonical form (bottom-up)."""
        if isinstance(self, Union):
            return union(*(part.simplify() for part in self.parts))
        if isinstance(self, Concat):
            return concat(*(part.simplify() for part in self.parts))
        if isinstance(self, Star):
            return star(self.inner.simplify())
        return self

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    def alphabet(self) -> FrozenSet[str]:
        """The symbols that occur in the expression."""
        if isinstance(self, Symbol):
            return frozenset({self.char})
        if isinstance(self, (Union, Concat)):
            return frozenset().union(*(part.alphabet() for part in self.parts))
        if isinstance(self, Star):
            return self.inner.alphabet()
        return frozenset()

    def nullable(self) -> bool:
        """True if the empty word belongs to the language."""
        if isinstance(self, (Epsilon, Star)):
            return True
        if isinstance(self, Union):
            return any(part.nullable() for part in self.parts)
        if isinstance(self, Concat):
            return all(part.nullable() for part in self.parts)
        return False                                  # Empty, Symbol

    # ------------------------------------------------------------------
    # 49. Brzozowski derivatives
    # ------------------------------------------------------------------
    def derivative(self, symbol: str) -> "Regex":
        """Brzozowski derivative: the words w such that (symbol w) is in the language.

        D_a(∅) = D_a(ε) = ∅        D_a(b) = ε if b = a, else ∅
        D_a(r|s) = D_a(r) | D_a(s)
        D_a(r s) = D_a(r) s  |  (D_a(s) if r is nullable)
        D_a(r*)  = D_a(r) r*

        Complexity
        ----------
        Linear in the size of the expression, per symbol.

        References
        ----------
        Brzozowski (1964), Derivatives of regular expressions.
        """
        if isinstance(self, Symbol):
            return EPSILON if self.char == symbol else EMPTY
        if isinstance(self, Union):
            return union(*(part.derivative(symbol) for part in self.parts))
        if isinstance(self, Concat):
            first, rest = self.parts[0], concat(*self.parts[1:])
            result = concat(first.derivative(symbol), rest)
            if first.nullable():
                result = union(result, rest.derivative(symbol))
            return result
        if isinstance(self, Star):
            return concat(self.inner.derivative(symbol), self)
        return EMPTY                                   # Empty, Epsilon

    def derivative_by_word(self, word: Iterable[str]) -> "Regex":
        """Derivative by a word (the symbols are cancelled from left to right)."""
        result = self
        for symbol in word:
            result = result.derivative(symbol)
        return result

    def matches(self, word: Iterable[str]) -> bool:
        """True if ``word`` is in the language: derive by the word, test nullability."""
        return self.derivative_by_word(word).nullable()

    # ------------------------------------------------------------------
    # 51. Thompson construction
    # ------------------------------------------------------------------
    def to_nfa(self, alphabet: Optional[Iterable[str]] = None):
        """ε-NFA of the expression by Thompson's construction.

        Every operator adds at most two states; the NFA has a single final
        state with no outgoing edge and an initial state with no incoming edge.

        Parameters
        ----------
        alphabet : iterable of str, optional
            Input symbols (default: the symbols of the expression). Needed for
            expressions without symbols such as ``ε`` or ``∅``.

        Complexity
        ----------
        O(size of the expression).

        References
        ----------
        Thompson (1968), Regular expression search algorithm.
        """
        from ..fa import ExtendedNFA  # imported here: avoids a circular import

        symbols = self._check_alphabet(alphabet)
        builder = _Thompson()
        start, accept = builder.build(self)
        rows = {state: {} for state in builder.states}
        for (source, symbol), targets in builder.edges.items():
            rows[source][symbol] = frozenset(targets)
        return ExtendedNFA(
            states=frozenset(builder.states),
            input_symbols=symbols,
            transitions=rows,
            initial_state=start,
            final_states=frozenset({accept}),
        )

    # ------------------------------------------------------------------
    # Positions (Glushkov): firstpos, lastpos, followpos
    # ------------------------------------------------------------------
    def _analyse_positions(self):
        """Number the symbol occurrences 1..n from left to right and compute first/last/follow.

        Returns ``(symbols, nullable, first, last, follow)``. Each occurrence of
        a symbol in the *canonical* expression is a position (``a|a`` is
        already ``a``, so it has a single position).
        """
        symbols = []
        follow = {}

        def visit(node):
            if isinstance(node, Symbol):
                symbols.append(node.char)
                position = len(symbols)
                follow[position] = set()
                return False, {position}, {position}
            if isinstance(node, Epsilon):
                return True, set(), set()
            if isinstance(node, Empty):
                return False, set(), set()
            if isinstance(node, Union):
                results = [visit(part) for part in node.parts]
                return (
                    any(r[0] for r in results),
                    set().union(*(r[1] for r in results)),
                    set().union(*(r[2] for r in results)),
                )
            if isinstance(node, Concat):
                nullable, first, last = visit(node.parts[0])
                for part in node.parts[1:]:
                    next_nullable, next_first, next_last = visit(part)
                    for position in last:
                        follow[position] |= next_first
                    first = first | next_first if nullable else first
                    last = next_last | last if next_nullable else next_last
                    nullable = nullable and next_nullable
                return nullable, first, last
            nullable, first, last = visit(node.inner)                      # Star
            for position in last:
                follow[position] |= first
            return True, first, last

        nullable, first, last = visit(self)
        return tuple(symbols), nullable, first, last, follow

    def positions(self) -> Tuple[str, ...]:
        """The symbol of each position: ``positions()[i - 1]`` is the symbol at position ``i``."""
        return self._analyse_positions()[0]

    def firstpos(self) -> FrozenSet[int]:
        """Positions (1-based) that can start a word of the language.

        Complexity
        ----------
        O(n^2) in the worst case (n = number of positions).

        References
        ----------
        Aho, Sethi & Ullman, Compilers, section on regular expressions to DFA.
        """
        return frozenset(self._analyse_positions()[2])

    def lastpos(self) -> FrozenSet[int]:
        """Positions (1-based) that can end a word of the language."""
        return frozenset(self._analyse_positions()[3])

    def followpos(self) -> Dict[int, FrozenSet[int]]:
        """``followpos()[i]``: positions that can come right after position ``i`` in a word."""
        return {position: frozenset(found) for position, found in self._analyse_positions()[4].items()}

    def to_glushkov_nfa(self, alphabet: Optional[Iterable[str]] = None):
        """NFA without epsilon edge (Glushkov / position automaton) of the expression.

        States are ``q0`` (initial) and ``q1 ... qn``, one per position. Edges:
        ``q0 --x--> qj`` for ``j`` in firstpos, and ``qi --x--> qj`` for ``j`` in
        followpos(i), where ``x`` is the symbol at position ``j``. Final states:
        lastpos, plus ``q0`` if the expression is nullable.

        Complexity
        ----------
        O(n^2) for n positions.

        References
        ----------
        Glushkov (1961); McNaughton & Yamada (1960).
        """
        from ..fa import ExtendedNFA  # imported here: avoids a circular import

        symbols = self._check_alphabet(alphabet)
        letters, nullable, first, last, follow = self._analyse_positions()
        names = [f"q{i}" for i in range(len(letters) + 1)]
        rows = {name: {} for name in names}
        for source, targets in [(0, first)] + sorted(follow.items()):
            for target in sorted(targets):
                row = rows[names[source]]
                row[letters[target - 1]] = frozenset(row.get(letters[target - 1], frozenset()) | {names[target]})
        finals = {names[i] for i in last} | ({names[0]} if nullable else set())
        return ExtendedNFA(
            states=frozenset(names),
            input_symbols=symbols,
            transitions=rows,
            initial_state=names[0],
            final_states=frozenset(finals),
        )

    # ------------------------------------------------------------------
    # Direct conversion to a DFA (derivative automaton)
    # ------------------------------------------------------------------
    def to_dfa(self, alphabet: Optional[Iterable[str]] = None):
        """Complete DFA whose states are the distinct derivatives of the expression.

        The initial state is the expression itself; reading ``a`` leads to
        ``D_a``; a state is final when it is nullable. The number of
        derivatives is finite thanks to the canonical form of the expressions.
        No NFA and no subset construction are needed.

        Complexity
        ----------
        At most one state per distinct derivative (exponential in the worst case).

        References
        ----------
        Brzozowski (1964).
        """
        from collections import deque
        from ..fa import ExtendedDFA  # imported here: avoids a circular import

        symbols = self._check_alphabet(alphabet)
        ordered = sorted(symbols)
        start = self.simplify()
        seen = {start}
        pending = deque([start])
        transitions = {}
        while pending:
            current = pending.popleft()
            row = {}
            for symbol in ordered:
                following = current.derivative(symbol)
                row[symbol] = following
                if following not in seen:
                    seen.add(following)
                    pending.append(following)
                    if len(seen) > MAX_DERIVATIVES:
                        raise RuntimeError("too many derivatives: automaton too large")
            transitions[current] = row
        return ExtendedDFA(
            states=frozenset(seen),
            input_symbols=symbols,
            transitions=transitions,
            initial_state=start,
            final_states=frozenset(state for state in seen if state.nullable()),
        )

    def equivalent(self, other: "Regex") -> bool:
        """True if both expressions denote the same language (via their DFAs)."""
        symbols = self.alphabet() | other.alphabet() or frozenset({"a"})
        return self.to_dfa(symbols).language_equals(other.to_dfa(symbols))

    def _check_alphabet(self, alphabet) -> FrozenSet[str]:
        symbols = self.alphabet() if alphabet is None else frozenset(alphabet)
        if not symbols:
            raise ValueError("this expression has no symbol: give an explicit alphabet")
        missing = self.alphabet() - symbols
        if missing:
            raise ValueError(f"symbols missing from the alphabet: {sorted(missing)}")
        return symbols


# ----------------------------------------------------------------------
# Nodes
# ----------------------------------------------------------------------
@dataclass(frozen=True, repr=False)
class Empty(Regex):
    """The empty language ∅."""


@dataclass(frozen=True, repr=False)
class Epsilon(Regex):
    """The language {ε} containing only the empty word."""


@dataclass(frozen=True, repr=False)
class Symbol(Regex):
    """One alphabet symbol (a single character)."""

    char: str

    def __post_init__(self):
        if len(self.char) != 1 or self.char in RESERVED or self.char.isspace():
            raise ValueError(f"invalid symbol {self.char!r}")


@dataclass(frozen=True, repr=False)
class Union(Regex):
    """Union of two or more expressions."""

    parts: Tuple[Regex, ...]


@dataclass(frozen=True, repr=False)
class Concat(Regex):
    """Concatenation of two or more expressions."""

    parts: Tuple[Regex, ...]


@dataclass(frozen=True, repr=False)
class Star(Regex):
    """Kleene star."""

    inner: Regex


EMPTY = Empty()
EPSILON = Epsilon()


# ----------------------------------------------------------------------
# Smart constructors (canonical form)
# ----------------------------------------------------------------------
def union(*parts: Regex) -> Regex:
    """Union: flattened, sorted, without duplicates, ∅ removed, ε absorbed by nullable parts."""
    flat = []
    for part in parts:
        if isinstance(part, Union):
            flat.extend(part.parts)
        elif not isinstance(part, Empty):
            flat.append(part)
    items = sorted(set(flat), key=str)
    others_nullable = any(p.nullable() for p in items if not isinstance(p, Epsilon))
    if others_nullable:
        items = [part for part in items if not isinstance(part, Epsilon)]
    if not items:
        return EMPTY
    if len(items) == 1:
        return items[0]
    return Union(tuple(items))


def concat(*parts: Regex) -> Regex:
    """Concatenation: flattened, ε removed, ∅ absorbing."""
    flat = []
    for part in parts:
        if isinstance(part, Empty):
            return EMPTY
        if isinstance(part, Concat):
            flat.extend(part.parts)
        elif not isinstance(part, Epsilon):
            flat.append(part)
    if not flat:
        return EPSILON
    if len(flat) == 1:
        return flat[0]
    return Concat(tuple(flat))


def star(inner: Regex) -> Regex:
    """Star: ∅* = ε* = ε, (r*)* = r*, (ε|r)* = r*."""
    if isinstance(inner, (Empty, Epsilon)):
        return EPSILON
    if isinstance(inner, Star):
        return inner
    if isinstance(inner, Union) and any(isinstance(p, Epsilon) for p in inner.parts):
        return star(union(*(p for p in inner.parts if not isinstance(p, Epsilon))))
    return Star(inner)


# ----------------------------------------------------------------------
# Display: minimal parentheses
# ----------------------------------------------------------------------
def _render(node: Regex):
    """Return (text, precedence level): 0 union, 1 concat, 2 star, 3 atom."""
    if isinstance(node, Empty):
        return "∅", 3
    if isinstance(node, Epsilon):
        return "ε", 3
    if isinstance(node, Symbol):
        return node.char, 3
    if isinstance(node, Union):
        return "|".join(_render(part)[0] for part in node.parts), 0
    if isinstance(node, Concat):
        texts = []
        for part in node.parts:
            text, level = _render(part)
            texts.append(f"({text})" if level < 1 else text)
        return "".join(texts), 1
    text, level = _render(node.inner)
    return (f"({text})" if level < 3 else text) + "*", 2


# ----------------------------------------------------------------------
# Parser (recursive descent)
# ----------------------------------------------------------------------
class _Parser:
    def __init__(self, text: str):
        self.chars = [char for char in text if not char.isspace()]
        self.position = 0

    def peek(self):
        return self.chars[self.position] if self.position < len(self.chars) else None

    def fail(self, message: str):
        raise ValueError(f"{message} at position {self.position}")

    def union(self) -> Regex:
        parts = [self.concat()]
        while self.peek() == "|":
            self.position += 1
            parts.append(self.concat())
        return union(*parts)

    def concat(self) -> Regex:
        parts = []
        while self.peek() not in (None, "|", ")"):
            parts.append(self.postfix())
        if not parts:
            self.fail("empty expression")
        return concat(*parts)

    def postfix(self) -> Regex:
        node = self.atom()
        while self.peek() in ("*", "+", "?"):
            operator = self.chars[self.position]
            self.position += 1
            if operator == "*":
                node = star(node)
            elif operator == "+":
                node = concat(node, star(node))
            else:
                node = union(node, EPSILON)
        return node

    def atom(self) -> Regex:
        char = self.peek()
        if char == "(":
            self.position += 1
            node = self.union()
            if self.peek() != ")":
                self.fail("missing closing parenthesis")
            self.position += 1
            return node
        if char in OPERATORS:
            self.fail(f"unexpected {char!r}")
        self.position += 1
        if char == "ε":
            return EPSILON
        if char == "∅":
            return EMPTY
        return Symbol(char)


def parse(text: str) -> Regex:
    """Parse ``text`` into a canonical ``Regex`` (ValueError on a syntax error)."""
    parser = _Parser(text)
    result = parser.union()
    if parser.position != len(parser.chars):
        parser.fail(f"unexpected {parser.peek()!r}")
    return result


# ----------------------------------------------------------------------
# Thompson construction helper
# ----------------------------------------------------------------------
class _Thompson:
    """Builds the states and edges of the Thompson automaton."""

    def __init__(self):
        self.states = []
        self.edges = {}

    def new(self) -> str:
        name = f"q{len(self.states)}"
        self.states.append(name)
        return name

    def link(self, source: str, symbol: str, target: str) -> None:
        self.edges.setdefault((source, symbol), set()).add(target)

    def build(self, node: Regex):
        """Return (start, accept) of the fragment recognising ``node``."""
        start, accept = self.new(), self.new()
        if isinstance(node, Epsilon):
            self.link(start, "", accept)
        elif isinstance(node, Symbol):
            self.link(start, node.char, accept)
        elif isinstance(node, Union):
            for part in node.parts:
                inner_start, inner_accept = self.build(part)
                self.link(start, "", inner_start)
                self.link(inner_accept, "", accept)
        elif isinstance(node, Concat):
            fragments = [self.build(part) for part in node.parts]
            self.link(start, "", fragments[0][0])
            for (_, previous_accept), (next_start, _) in zip(fragments, fragments[1:]):
                self.link(previous_accept, "", next_start)
            self.link(fragments[-1][1], "", accept)
        elif isinstance(node, Star):
            inner_start, inner_accept = self.build(node.inner)
            self.link(start, "", inner_start)
            self.link(start, "", accept)
            self.link(inner_accept, "", inner_start)
            self.link(inner_accept, "", accept)
        return start, accept                                # Empty: no edge at all
