"""Grammar mixin: from an automaton to a regular grammar."""

from ..._order import canon_repr
from .visualisation import _pretty


class GrammaireMixin:
    """Regular grammars of an automaton. No state, no ``__init__``."""

    __slots__ = ()

    def _variable_names(self):
        """One variable name per state: readable, unique, and never equal to a terminal."""
        used = set(self.input_symbols)
        names = {}
        for state in sorted(self.states, key=canon_repr):
            name = _pretty(state)
            while name in used:
                name += "'"
            used.add(name)
            names[state] = name
        return names

    def to_right_grammar(self):
        """Right-linear grammar of the language: states become variables.

        * every transition ``q --a--> p`` gives the rule ``Q -> a P``;
        * every epsilon transition ``q --ε--> p`` gives ``Q -> P``;
        * every final state ``q`` gives ``Q -> ε``;
        * the start symbol is the variable of the initial state.

        Complexity
        ----------
        O(|Q| + |E| log |E|).

        References
        ----------
        Hopcroft, Motwani & Ullman, regular grammars and finite automata.
        """
        from ...grammar import Grammar

        self._require_symbol_labels("to_right_grammar")
        names = self._variable_names()
        rules = []
        for source, target, symbol in sorted(self._edges(), key=canon_repr):
            rhs = (names[target],) if self._is_epsilon(symbol) else (symbol, names[target])
            rules.append((names[source], rhs))
        for final in sorted(self._final_states(), key=canon_repr):
            rules.append((names[final], ()))
        return Grammar.from_rules(rules, start=names[self.initial_state], terminals=self.input_symbols)

    def to_left_grammar(self):
        """Left-linear grammar of the language (rules of the form ``A -> B a``).

        Obtained from the right-linear grammar of the *mirror* automaton, with
        every right-hand side reversed; the start variable is therefore the
        initial state of the mirror automaton (``start`` or similar).

        Complexity
        ----------
        O(|Q| + |E| log |E|).
        """
        return self.reverse().to_right_grammar().reversed()
