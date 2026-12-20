"""Transformations of context-free grammars (mixin of ``Grammar``).

Classical cleaning and normalisation algorithms. Each method returns a *new*
grammar generating the same language (the original is never modified), except
that the empty word is handled explicitly: when it belongs to the language, a
new start symbol with the rule ``S' -> ε`` is introduced.

Pipeline of ``to_chomsky_normal_form``::

    remove_epsilon_rules -> remove_unit_rules -> remove_useless_symbols
    -> isolate terminals (T_a -> a) -> binarise long right-hand sides
"""

from typing import Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

Rule = Tuple[str, Tuple[str, ...]]


class GrammarTransformMixin:
    """Analysis and normal forms of a context-free grammar. No state, no ``__init__``."""

    __slots__ = ()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _fresh_variable(self, base: str, taken: Iterable[str] = ()) -> str:
        """A variable name that is neither a symbol of the grammar nor in ``taken``."""
        used = set(self.variables) | set(self.terminals) | set(taken)
        candidate, number = base, 0
        while candidate in used:
            number += 1
            candidate = f"{base}{number}"
        return candidate

    def _rebuild(self, rules: Iterable[Rule], start: Optional[str] = None):
        """Grammar over the same terminals with the given rules (variables = those used)."""
        rules = list(rules)
        start = self.start if start is None else start
        variables = {start} | {v for v, _ in rules} | {s for _, rhs in rules for s in rhs if s not in self.terminals}
        unique: List[Rule] = []
        for rule in rules:
            if rule not in unique:
                unique.append(rule)
        return type(self)(frozenset(variables), self.terminals, tuple(unique), start)

    # ------------------------------------------------------------------
    # Analysis
    # ------------------------------------------------------------------
    def nullable_variables(self) -> FrozenSet[str]:
        """Variables that derive the empty word (fixed point).

        Complexity
        ----------
        O(|V| * size of the grammar).
        """
        nullable: Set[str] = set()
        changed = True
        while changed:
            changed = False
            for variable, rhs in self.rules:
                if variable not in nullable and all(symbol in nullable for symbol in rhs):
                    nullable.add(variable)
                    changed = True
        return frozenset(nullable)

    def generating_variables(self) -> FrozenSet[str]:
        """Variables that derive at least one word of terminals (fixed point)."""
        generating: Set[str] = set()
        changed = True
        while changed:
            changed = False
            for variable, rhs in self.rules:
                if variable not in generating and all(
                    symbol in self.terminals or symbol in generating for symbol in rhs
                ):
                    generating.add(variable)
                    changed = True
        return frozenset(generating)

    def reachable_symbols(self) -> FrozenSet[str]:
        """Symbols (variables and terminals) that occur in a derivation from the start symbol."""
        reached: Set[str] = {self.start}
        pending = [self.start]
        while pending:
            current = pending.pop()
            for variable, rhs in self.rules:
                if variable == current:
                    for symbol in rhs:
                        if symbol not in reached:
                            reached.add(symbol)
                            pending.append(symbol)
        return frozenset(reached)

    def is_empty_language(self) -> bool:
        """True if the grammar generates no word (the start symbol is not generating)."""
        return self.start not in self.generating_variables()

    # ------------------------------------------------------------------
    # Cleaning
    # ------------------------------------------------------------------
    def remove_useless_symbols(self):
        """Equivalent grammar without non-generating nor unreachable variables.

        Order matters: first remove the variables that generate nothing (and
        the rules that use them), then the symbols that are no longer reachable.
        If the language is empty, only the start symbol is kept, without rule.

        Complexity
        ----------
        O(|V| * size of the grammar).

        References
        ----------
        Hopcroft, Motwani & Ullman, eliminating useless symbols.
        """
        generating = self.generating_variables()
        if self.start not in generating:
            return self._rebuild([])
        kept = [
            (variable, rhs)
            for variable, rhs in self.rules
            if variable in generating and all(s in self.terminals or s in generating for s in rhs)
        ]
        reachable = self._rebuild(kept).reachable_symbols()
        return self._rebuild([(v, rhs) for v, rhs in kept if v in reachable])

    def remove_epsilon_rules(self):
        """Equivalent grammar without ε-rule (except ``S' -> ε`` if ε is in the language).

        For every rule, every subset of its nullable variables may be deleted
        from the right-hand side. If the start symbol is nullable, a new start
        symbol ``S'`` with rules ``S' -> S | ε`` is added.

        Complexity
        ----------
        O(2^k) rules per rule with k nullable occurrences (exponential in the
        worst case, linear after binarisation).
        """
        nullable = self.nullable_variables()
        rules: List[Rule] = []
        for variable, rhs in self.rules:
            options: List[Tuple[str, ...]] = [()]
            for symbol in rhs:
                extended = [prefix + (symbol,) for prefix in options]
                if symbol in nullable:
                    extended += options
                options = extended
            rules.extend((variable, option) for option in options if option)
        start = self.start
        if self.start in nullable:
            start = self._fresh_variable(self.start + "'")
            rules = [(start, (self.start,)), (start, ())] + rules
        return self._rebuild(rules, start)

    def _unit_pairs(self) -> FrozenSet[Tuple[str, str]]:
        """Pairs (A, B) with A =>* B using only unit rules (A, A included)."""
        pairs: Set[Tuple[str, str]] = {(v, v) for v in self.variables}
        changed = True
        while changed:
            changed = False
            for variable, rhs in self.rules:
                if len(rhs) == 1 and rhs[0] in self.variables:
                    for (a, b) in list(pairs):
                        if b == variable and (a, rhs[0]) not in pairs:
                            pairs.add((a, rhs[0]))
                            changed = True
        return frozenset(pairs)

    def remove_unit_rules(self):
        """Equivalent grammar without unit rule ``A -> B``.

        For every pair (A, B) such that A derives B by unit rules, every
        non-unit rule ``B -> w`` gives the rule ``A -> w``.

        Complexity
        ----------
        O(|V|^2 * |rules|).
        """
        pairs = self._unit_pairs()
        rules = [
            (a, rhs)
            for (a, b) in sorted(pairs)
            for variable, rhs in self.rules
            if variable == b and not (len(rhs) == 1 and rhs[0] in self.variables)
        ]
        return self._rebuild(rules)

    # ------------------------------------------------------------------
    # Chomsky normal form
    # ------------------------------------------------------------------
    def is_chomsky_normal_form(self) -> bool:
        """True if every rule is ``A -> B C`` or ``A -> a`` (or ``S -> ε`` with S on no right-hand side)."""
        for variable, rhs in self.rules:
            if len(rhs) == 2 and all(symbol in self.variables for symbol in rhs):
                continue
            if len(rhs) == 1 and rhs[0] in self.terminals:
                continue
            if not rhs and variable == self.start and not any(
                self.start in other for _, other in self.rules
            ):
                continue
            return False
        return True

    def to_chomsky_normal_form(self):
        """Equivalent grammar in Chomsky normal form.

        Steps: remove ε-rules, unit rules and useless symbols; replace each
        terminal ``a`` inside a long right-hand side by a variable ``T_a``
        (with the rule ``T_a -> a``); cut right-hand sides of length > 2 into
        chains of binary rules.

        Complexity
        ----------
        Size of the result is O(size of the grammar^2) in the worst case.

        References
        ----------
        Hopcroft, Motwani & Ullman, Chomsky normal form.
        """
        cleaned = self.remove_epsilon_rules().remove_unit_rules().remove_useless_symbols()
        taken: Set[str] = set()
        wrappers: Dict[str, str] = {}
        rules: List[Rule] = []
        for variable, rhs in cleaned.rules:
            if len(rhs) >= 2:
                body = []
                for symbol in rhs:
                    if symbol in cleaned.terminals:
                        if symbol not in wrappers:
                            wrappers[symbol] = cleaned._fresh_variable(f"T_{symbol}", taken)
                            taken.add(wrappers[symbol])
                        body.append(wrappers[symbol])
                    else:
                        body.append(symbol)
                rhs = tuple(body)
            rules.append((variable, rhs))
        for terminal, name in sorted(wrappers.items()):
            rules.append((name, (terminal,)))
        final: List[Rule] = []
        for variable, rhs in rules:
            current = variable
            while len(rhs) > 2:
                helper = cleaned._fresh_variable(f"{variable}_", taken)
                taken.add(helper)
                final.append((current, (rhs[0], helper)))
                current, rhs = helper, rhs[1:]
            final.append((current, rhs))
        return cleaned._rebuild(final)

    def cyk(self, word: Iterable[str]) -> bool:
        """True if the grammar generates ``word`` (Cocke-Younger-Kasami algorithm).

        The grammar is first put in Chomsky normal form. ``table[i][l]`` is the
        set of variables deriving the factor of length ``l`` starting at ``i``.

        Complexity
        ----------
        O(n^3 * |G|) for a word of length n and a grammar in normal form.

        References
        ----------
        Cocke (1970), Younger (1967), Kasami (1965).
        """
        letters = tuple(word)
        normal = self.to_chomsky_normal_form()
        if not letters:
            return (normal.start, ()) in normal.rules
        terminal_rules: Dict[str, Set[str]] = {}
        binary_rules: List[Tuple[str, str, str]] = []
        for variable, rhs in normal.rules:
            if len(rhs) == 1:
                terminal_rules.setdefault(rhs[0], set()).add(variable)
            elif len(rhs) == 2:
                binary_rules.append((variable, rhs[0], rhs[1]))
        size = len(letters)
        table = [[set() for _ in range(size + 1)] for _ in range(size)]
        for i, letter in enumerate(letters):
            table[i][1] = set(terminal_rules.get(letter, set()))
        for length in range(2, size + 1):
            for i in range(size - length + 1):
                for cut in range(1, length):
                    left, right = table[i][cut], table[i + cut][length - cut]
                    for variable, first, second in binary_rules:
                        if first in left and second in right:
                            table[i][length].add(variable)
        return normal.start in table[0][size]

    # ------------------------------------------------------------------
    # Derivations of a word
    # ------------------------------------------------------------------
    def leftmost_derivation(self, word: Iterable[str]):
        """Sentential forms of a leftmost derivation of ``word`` (tuple of tuples), or None.

        Built from the derivation tree found by ``parse_tree``: always
        expanding the leftmost variable. For an ambiguous grammar there may be
        other derivations.
        """
        tree = self.parse_tree(word)
        return None if tree is None else tree.leftmost_derivation()

    def rightmost_derivation(self, word: Iterable[str]):
        """Sentential forms of a rightmost derivation of ``word`` (tuple of tuples), or None."""
        tree = self.parse_tree(word)
        return None if tree is None else tree.rightmost_derivation()
