"""Context-free grammars, with a focus on regular (linear) grammars.

A grammar is immutable. Its rules are pairs ``(variable, right-hand side)``
where the right-hand side is a tuple of symbols; the empty tuple is ε.

Text format (``Grammar.parse``)::

    S -> a S | b A | ε
    A -> b A | ε

One rule per line (or separated by ``;``), alternatives separated by ``|``,
``ε`` for the empty word. Symbols are separated by spaces; an alternative
without any space is read character by character (``aS`` means ``a S``),
except when it is exactly the name of a variable (``S -> S1`` is one symbol).
The variables are the left-hand sides; every other symbol is a terminal.
"""

from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, List, Optional, Tuple

from .transformations import GrammarTransformMixin
from .tree import EPSILON, ParseTree

Rule = Tuple[str, Tuple[str, ...]]


@dataclass(frozen=True)
class Grammar(GrammarTransformMixin):
    """An immutable context-free grammar."""

    variables: FrozenSet[str]
    terminals: FrozenSet[str]
    rules: Tuple[Rule, ...]
    start: str

    def __post_init__(self):
        if self.variables & self.terminals:
            raise ValueError(f"symbols both variable and terminal: {sorted(self.variables & self.terminals)}")
        if self.start not in self.variables:
            raise ValueError(f"the start symbol {self.start!r} is not a variable")
        known = self.variables | self.terminals
        for variable, rhs in self.rules:
            if variable not in self.variables:
                raise ValueError(f"left-hand side {variable!r} is not a variable")
            for symbol in rhs:
                if symbol not in known:
                    raise ValueError(f"unknown symbol {symbol!r} in the rule for {variable!r}")

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    @classmethod
    def from_rules(cls, rules: Iterable[Rule], start: str, terminals: Optional[Iterable[str]] = None):
        """Build a grammar from rules.

        If ``terminals`` is given, every other symbol is a variable; otherwise
        the variables are the left-hand sides (plus ``start``) and every other
        symbol is a terminal. Duplicate rules are removed.
        """
        unique: List[Rule] = []
        for variable, rhs in rules:
            rule = (variable, tuple(rhs))
            if rule not in unique:
                unique.append(rule)
        if terminals is not None:
            terminal_set = frozenset(terminals)
            symbols = {start} | {v for v, _ in unique} | {s for _, rhs in unique for s in rhs}
            variables = frozenset(symbols - terminal_set)
        else:
            variables = frozenset({start} | {v for v, _ in unique})
            terminal_set = frozenset(s for _, rhs in unique for s in rhs) - variables
        return cls(variables, terminal_set, tuple(unique), start)

    @classmethod
    def parse(cls, text: str) -> "Grammar":
        """Read a grammar from text (see the module docstring for the format)."""
        lines = [line.strip() for chunk in text.splitlines() for line in chunk.split(";") if line.strip()]
        if not lines:
            raise ValueError("empty grammar")
        parsed: List[Tuple[str, List[str]]] = []
        for line in lines:
            line = line.replace("→", "->")
            if "->" not in line:
                raise ValueError(f"missing '->' in rule {line!r}")
            left, right = line.split("->", 1)
            left = left.strip()
            if not left or any(ch.isspace() for ch in left):
                raise ValueError(f"invalid left-hand side in rule {line!r}")
            parsed.append((left, right.split("|")))
        variables = {left for left, _ in parsed}
        rules: List[Rule] = []
        for left, alternatives in parsed:
            for alternative in alternatives:
                alternative = alternative.strip()
                if not alternative:
                    raise ValueError(f"empty alternative in the rule for {left!r} (write ε)")
                if any(ch.isspace() for ch in alternative):
                    tokens = alternative.split()
                elif alternative in variables:
                    tokens = [alternative]                    # une variable à nom long, seule
                else:
                    tokens = list(alternative)
                if EPSILON in tokens:
                    if tokens != [EPSILON]:
                        raise ValueError(f"ε cannot be mixed with other symbols: {alternative!r}")
                    tokens = []
                for token in tokens:
                    if token.isupper() and token not in variables:
                        raise ValueError(f"undefined variable {token!r} (no rule starts with it)")
                rules.append((left, tuple(tokens)))
        return cls.from_rules(rules, start=parsed[0][0])

    # ------------------------------------------------------------------
    # Display and access
    # ------------------------------------------------------------------
    @property
    def productions(self) -> Dict[str, Tuple[Tuple[str, ...], ...]]:
        """The right-hand sides of each variable, in order of appearance."""
        grouped: Dict[str, List[Tuple[str, ...]]] = {}
        for variable, rhs in self.rules:
            grouped.setdefault(variable, []).append(rhs)
        return {variable: tuple(rhs_list) for variable, rhs_list in grouped.items()}

    def __str__(self) -> str:
        """The rules as text, the start symbol first (``parse`` reads it back as the start)."""
        productions = self.productions
        order = sorted(productions, key=lambda variable: variable != self.start)   # stable sort
        lines = []
        for variable in order:
            texts = [" ".join(rhs) if rhs else EPSILON for rhs in productions[variable]]
            lines.append(f"{variable} -> " + " | ".join(texts))
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Classification
    # ------------------------------------------------------------------
    def is_right_linear(self) -> bool:
        """True if every rule is ``A -> w`` or ``A -> w B`` (w a word of terminals)."""
        for _variable, rhs in self.rules:
            body = rhs[:-1] if rhs and rhs[-1] in self.variables else rhs
            if any(symbol in self.variables for symbol in body):
                return False
        return True

    def is_left_linear(self) -> bool:
        """True if every rule is ``A -> w`` or ``A -> B w``."""
        for _variable, rhs in self.rules:
            body = rhs[1:] if rhs and rhs[0] in self.variables else rhs
            if any(symbol in self.variables for symbol in body):
                return False
        return True

    def is_regular(self) -> bool:
        """True if the grammar is right-linear or left-linear (it then defines a regular language)."""
        return self.is_right_linear() or self.is_left_linear()

    def reversed(self) -> "Grammar":
        """The grammar of the mirror language (every right-hand side is reversed).

        A right-linear grammar becomes left-linear and conversely.
        """
        return Grammar(
            self.variables, self.terminals,
            tuple((variable, tuple(reversed(rhs))) for variable, rhs in self.rules),
            self.start,
        )

    # ------------------------------------------------------------------
    # 56. Parse trees
    # ------------------------------------------------------------------
    def _match(self, rhs, i, j, word, facts):
        """Split positions i..j into one span per symbol of ``rhs`` (or None).

        A terminal covers one letter; a variable B covers a span (p, q) when
        ``(B, p, q)`` is already known to derive that factor.
        """
        layers = [{i: None}]
        for symbol in rhs:
            reached: Dict[int, int] = {}
            for position in layers[-1]:
                if symbol in self.variables:
                    for end in range(position, j + 1):
                        if (symbol, position, end) in facts:
                            reached.setdefault(end, position)
                elif position < j and word[position] == symbol:
                    reached.setdefault(position + 1, position)
            if not reached:
                return None
            layers.append(reached)
        if j not in layers[-1]:
            return None
        path = [j]
        for layer in range(len(rhs), 0, -1):
            path.append(layers[layer][path[-1]])
        return tuple(reversed(path))

    def _facts(self, word: Tuple[str, ...]):
        """Fixed point: every (variable, i, j) that derives word[i:j], with a witness.

        A fact is recorded only when its justification uses facts recorded
        *before* it, so the witnesses never loop (even with ε or unit rules,
        or left recursion) and a finite tree can always be rebuilt.
        """
        facts: Dict[Tuple[str, int, int], Tuple[Tuple[str, ...], Tuple[int, ...]]] = {}
        changed = True
        while changed:
            changed = False
            for width in range(len(word) + 1):
                for i in range(len(word) - width + 1):
                    j = i + width
                    for variable, rhs in self.rules:
                        if (variable, i, j) in facts:
                            continue
                        path = self._match(rhs, i, j, word, facts)
                        if path is not None:
                            facts[(variable, i, j)] = (rhs, path)
                            changed = True
        return facts

    def _build(self, variable, i, j, facts) -> ParseTree:
        rhs, path = facts[(variable, i, j)]
        if not rhs:
            return ParseTree(variable, (ParseTree(EPSILON),))
        children = []
        for position, symbol in enumerate(rhs):
            if symbol in self.variables:
                children.append(self._build(symbol, path[position], path[position + 1], facts))
            else:
                children.append(ParseTree(symbol))
        return ParseTree(variable, tuple(children))

    def parse_tree(self, word: Iterable[str]) -> Optional[ParseTree]:
        """A derivation tree of ``word`` from the start symbol, or None if the word is not generated.

        Works for any context-free grammar (ε-rules, unit rules, left
        recursion, ambiguity: one tree is returned). Written as a plain
        fixed-point computation on the factors of the word, not as an
        optimised parser.

        Complexity
        ----------
        Polynomial in the length n of the word (about O(n^4 * |rules|) in the
        worst case): naive on purpose.
        """
        letters = tuple(word)
        facts = self._facts(letters)
        if (self.start, 0, len(letters)) not in facts:
            return None
        return self._build(self.start, 0, len(letters), facts)

    def derives(self, word: Iterable[str]) -> bool:
        """True if the grammar generates ``word``."""
        letters = tuple(word)
        return (self.start, 0, len(letters)) in self._facts(letters)

    def is_valid_tree(self, tree: ParseTree) -> bool:
        """True if every inner node of ``tree`` applies a rule of the grammar and the root is the start symbol."""
        if tree.label != self.start:
            return False
        return all(rule in self.rules for rule in tree.rules())

    def tree_from_leftmost_rules(self, rules: Iterable[Rule]) -> ParseTree:
        """Build the tree of a leftmost derivation given as the list of rules applied.

        Each rule expands the leftmost variable still present, so the rules are
        consumed in pre-order of the tree.

        Raises
        ------
        ValueError
            If a rule is not in the grammar, does not match the variable to
            expand, or if the list is too short or too long.
        """
        sequence = [(variable, tuple(rhs)) for variable, rhs in rules]
        position = [0]

        def build(variable: str) -> ParseTree:
            if position[0] >= len(sequence):
                raise ValueError("the derivation is incomplete (a variable is left unexpanded)")
            rule = sequence[position[0]]
            position[0] += 1
            if rule[0] != variable:
                raise ValueError(f"rule {rule} does not expand {variable!r}")
            if rule not in self.rules:
                raise ValueError(f"rule {rule} is not in the grammar")
            if not rule[1]:
                return ParseTree(variable, (ParseTree(EPSILON),))
            return ParseTree(
                variable,
                tuple(build(s) if s in self.variables else ParseTree(s) for s in rule[1]),
            )

        tree = build(self.start)
        if position[0] != len(sequence):
            raise ValueError("the derivation has more rules than needed")
        return tree

    def words_up_to(self, length: int) -> Tuple[str, ...]:
        """All the generated words of length at most ``length``, shortest then alphabetical."""
        import itertools

        letters = sorted(self.terminals)
        found = []
        for size in range(length + 1):
            for combination in itertools.product(letters, repeat=size):
                if self.derives(combination):
                    found.append("".join(combination))
        return tuple(found)

    # ------------------------------------------------------------------
    # 55. Grammar -> automaton
    # ------------------------------------------------------------------
    def to_nfa(self, alphabet: Optional[Iterable[str]] = None):
        """ε-NFA of a regular grammar (variables become states, rules become transitions).

        Right-linear case:

        * ``A -> a B``  gives a transition ``A --a--> B`` (longer words go through new states);
        * ``A -> B``    gives an ε-transition ``A --ε--> B``;
        * ``A -> ε``    makes ``A`` final;
        * ``A -> a``    gives ``A --a--> F`` where ``F`` is a new final state.

        A left-linear grammar is handled through its mirror: the NFA of
        ``reversed()`` is reversed back.

        Raises
        ------
        ValueError
            If the grammar is not regular, or has no terminal and no alphabet is given.

        Complexity
        ----------
        O(size of the grammar).
        """
        from ..fa import ExtendedNFA  # imported here: avoids a circular import

        symbols = frozenset(self.terminals if alphabet is None else alphabet)
        if not symbols:
            raise ValueError("the grammar has no terminal: give an explicit alphabet")
        if not self.terminals <= symbols:
            raise ValueError(f"terminals missing from the alphabet: {sorted(self.terminals - symbols)}")
        if not self.is_right_linear():
            if self.is_left_linear():
                return self.reversed().to_nfa(symbols).reverse()
            raise ValueError("the grammar is not regular (not right-linear nor left-linear)")

        states = set(self.variables)
        edges: Dict[Tuple[str, str], set] = {}
        finals = set()
        counter = [0]

        def fresh(prefix: str) -> str:
            while True:
                counter[0] += 1
                name = f"{prefix}{counter[0]}"
                if name not in states:
                    states.add(name)
                    return name

        accept = None
        for variable, rhs in self.rules:
            target = rhs[-1] if rhs and rhs[-1] in self.variables else None
            letters = rhs[:-1] if target is not None else rhs
            if not letters:
                if target is not None:
                    edges.setdefault((variable, ""), set()).add(target)      # unit rule
                else:
                    finals.add(variable)                                     # A -> ε
                continue
            if target is None and accept is None:
                accept = fresh("F")
                finals.add(accept)
            current = variable
            for position, letter in enumerate(letters):
                if position == len(letters) - 1:
                    following = target if target is not None else accept
                else:
                    following = fresh("m")
                edges.setdefault((current, letter), set()).add(following)
                current = following
        rows = {state: {} for state in states}
        for (source, symbol), targets in edges.items():
            rows[source][symbol] = frozenset(targets)
        return ExtendedNFA(
            states=frozenset(states),
            input_symbols=symbols,
            transitions=rows,
            initial_state=self.start,
            final_states=frozenset(finals),
        )
