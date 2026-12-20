"""``Language``: a regular language seen as a mathematical object.

The rest of the library manipulates *representations* (automata, regular
expressions, grammars). A ``Language`` hides the representation: it stores the
*minimal complete DFA* of the language, which is unique up to renaming, so two
languages are equal exactly when their minimal DFAs are isomorphic. Every
operation returns a new ``Language`` (objects are immutable).

>>> from automata_extensions import Language
>>> L1 = Language.from_regex("a*b")
>>> L2 = Language.from_regex("ab*")
>>> "aab" in L1
True
>>> L1.union(L2) == Language.from_regex("a*b|ab*")
True
>>> L1.shuffle(L2).accepts("aabb")
True
>>> list(L1.words(max_length=3))
['b', 'ab', 'aab']

All binary operations require the same alphabet (use ``with_alphabet`` to
enlarge one), which avoids the classical mistake of comparing automata over
different alphabets.
"""

from collections import deque
from typing import FrozenSet, Iterable, Iterator, Optional, Tuple, Union

from .fa import ExtendedDFA, ExtendedFA, ExtendedNFA
from .grammar import Grammar
from .regex import Regex, parse

Word = Union[str, Tuple[str, ...]]


class Language:
    """An immutable regular language (stored as its minimal complete DFA)."""

    __slots__ = ("_dfa", "_canonical_form")

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def __init__(self, automaton: ExtendedFA):
        """Language recognised by ``automaton`` (an ExtendedDFA, ExtendedNFA or ExtendedGNFA)."""
        if not isinstance(automaton, ExtendedFA):
            raise TypeError(f"expected an extended automaton, got {type(automaton).__name__}")
        if isinstance(automaton, ExtendedDFA):
            dfa = automaton.minimize()
        else:
            dfa = automaton.to_dfa().minimize()
        object.__setattr__(self, "_dfa", self._renamed(dfa))
        object.__setattr__(self, "_canonical_form", None)

    @staticmethod
    def _renamed(dfa: ExtendedDFA) -> ExtendedDFA:
        """The same complete DFA with states ``q0, q1, ...`` numbered in breadth-first order.

        The numbering follows the alphabetical order of the letters, so two
        isomorphic minimal DFAs get exactly the same states and transitions.
        """
        letters = sorted(dfa.input_symbols)
        table = {(s, a): t for s, t, a in dfa._edges()}
        number = {dfa.initial_state: 0}
        queue = deque([dfa.initial_state])
        while queue:
            state = queue.popleft()
            for letter in letters:
                target = table[(state, letter)]
                if target not in number:
                    number[target] = len(number)
                    queue.append(target)
        name = {state: f"q{index}" for state, index in number.items()}
        return ExtendedDFA(
            states=frozenset(name.values()),
            input_symbols=dfa.input_symbols,
            transitions={
                name[state]: {letter: name[table[(state, letter)]] for letter in letters}
                for state in number
            },
            initial_state="q0",
            final_states=frozenset(name[state] for state in number if state in dfa.final_states),
        )

    def __setattr__(self, name, value):
        raise AttributeError("Language objects are immutable")

    def __delattr__(self, name):
        raise AttributeError("Language objects are immutable")

    @classmethod
    def from_automaton(cls, automaton: ExtendedFA) -> "Language":
        """Language of an automaton."""
        return cls(automaton)

    @classmethod
    def from_regex(cls, regex: Union[str, Regex], alphabet: Optional[Iterable[str]] = None) -> "Language":
        """Language of a regular expression (text or ``Regex``), over ``alphabet``.

        The default alphabet is the set of symbols of the expression.
        """
        node = parse(regex) if isinstance(regex, str) else regex
        return cls(node.to_dfa(alphabet))

    @classmethod
    def from_grammar(cls, grammar: Grammar, alphabet: Optional[Iterable[str]] = None) -> "Language":
        """Language of a *regular* (right- or left-linear) grammar.

        Raises
        ------
        ValueError
            If the grammar is not regular (a general context-free language is
            not regular, so it cannot be represented here).
        """
        return cls(grammar.to_nfa(alphabet))

    @classmethod
    def from_words(cls, words: Iterable[str], alphabet: Iterable[str]) -> "Language":
        """The finite language made of ``words``."""
        symbols = frozenset(alphabet)
        return cls(ExtendedDFA.from_finite_language(language=set(words), input_symbols=symbols))

    @classmethod
    def empty(cls, alphabet: Iterable[str]) -> "Language":
        """The empty language over ``alphabet``."""
        return cls.from_words((), alphabet)

    @classmethod
    def epsilon(cls, alphabet: Iterable[str]) -> "Language":
        """The language ``{ε}`` containing only the empty word."""
        return cls.from_words(("",), alphabet)

    @classmethod
    def universal(cls, alphabet: Iterable[str]) -> "Language":
        """The language of all the words over ``alphabet``."""
        return cls.empty(alphabet).complement()

    # ------------------------------------------------------------------
    # Representations
    # ------------------------------------------------------------------
    @property
    def alphabet(self) -> FrozenSet[str]:
        """The alphabet of the language."""
        return frozenset(self._dfa.input_symbols)

    def to_dfa(self) -> ExtendedDFA:
        """The minimal complete DFA of the language."""
        return self._dfa

    def to_nfa(self) -> ExtendedNFA:
        """The minimal DFA seen as an NFA."""
        return self._dfa.to_nfa()

    def to_regex(self, method: str = "elimination") -> Regex:
        """A regular expression of the language (see ``ExtendedFA.to_regex`` for ``method``)."""
        return self._dfa.trim().to_regex(method)

    def to_grammar(self) -> Grammar:
        """A right-linear grammar of the language (built on the trimmed minimal DFA)."""
        return self._dfa.trim().to_right_grammar()

    to_cfg = to_grammar     # the grammar is context-free (and even regular)

    def with_alphabet(self, alphabet: Iterable[str]) -> "Language":
        """The same language seen over a larger alphabet (new letters lead nowhere).

        Raises
        ------
        ValueError
            If ``alphabet`` does not contain the current one.
        """
        symbols = frozenset(alphabet)
        if not self.alphabet <= symbols:
            raise ValueError("the new alphabet must contain the current one")
        dfa = self._dfa
        extra = symbols - self.alphabet
        if not extra:
            return self
        sink = dfa._fresh_state("sink")
        transitions = {state: dict(row) for state, row in dfa.transitions.items()}
        for row in transitions.values():
            row.update({letter: sink for letter in extra})
        transitions[sink] = {letter: sink for letter in symbols}
        return Language(ExtendedDFA(
            states=frozenset(dfa.states) | {sink},
            input_symbols=symbols,
            transitions=transitions,
            initial_state=dfa.initial_state,
            final_states=frozenset(dfa.final_states),
        ))

    # ------------------------------------------------------------------
    # Membership and enumeration
    # ------------------------------------------------------------------
    def accepts(self, word: Iterable[str]) -> bool:
        """True if ``word`` belongs to the language.

        Raises
        ------
        ValueError
            If a letter is not in the alphabet.
        """
        return self._dfa.run(word).accepted

    def __contains__(self, word) -> bool:
        return self.accepts(word)

    def words(self, max_length: Optional[int] = None) -> Iterator[str]:
        """The words of the language in shortlex order (shortest first, then alphabetical).

        Parameters
        ----------
        max_length : int, optional
            Longest word produced. May be omitted for a finite language.

        Raises
        ------
        ValueError
            If the language is infinite and ``max_length`` is not given.

        Complexity
        ----------
        Each word costs O(its length); dead ends are cut using the trimmed DFA.
        """
        trimmed = self._dfa.trim()
        if self.is_empty():
            return
        if max_length is None:
            if self.is_infinite():
                raise ValueError("the language is infinite: give max_length")
            max_length = len(trimmed.states)
        table = {(s, a): t for s, t, a in trimmed._edges()}
        letters = sorted(trimmed.input_symbols)
        finals = trimmed._final_states()
        level = [("", trimmed.initial_state)]
        for _ in range(max_length + 1):
            for word, state in level:
                if state in finals:
                    yield word
            level = [
                (word + letter, table[(state, letter)])
                for word, state in level
                for letter in letters
                if (state, letter) in table
            ]

    # ------------------------------------------------------------------
    # Operations (each one returns a new Language)
    # ------------------------------------------------------------------
    def _same_alphabet(self, other: "Language") -> "Language":
        """Check that ``other`` is a Language over the same alphabet."""
        if not isinstance(other, Language):
            raise TypeError(f"expected a Language, got {type(other).__name__}")
        if self.alphabet != other.alphabet:
            raise ValueError(
                f"different alphabets: {sorted(self.alphabet)} and {sorted(other.alphabet)} "
                "(use with_alphabet to enlarge one of them)"
            )
        return other

    def union(self, other: "Language") -> "Language":
        """L1 ∪ L2."""
        return Language(self._dfa.language_union(self._same_alphabet(other)._dfa))

    def intersection(self, other: "Language") -> "Language":
        """L1 ∩ L2."""
        return Language(self._dfa.language_intersection(self._same_alphabet(other)._dfa))

    def difference(self, other: "Language") -> "Language":
        """L1 ∖ L2."""
        return Language(self._dfa.language_difference(self._same_alphabet(other)._dfa))

    def symmetric_difference(self, other: "Language") -> "Language":
        """Words in exactly one of the two languages."""
        return Language(self._dfa.language_symmetric_difference(self._same_alphabet(other)._dfa))

    def concatenate(self, other: "Language") -> "Language":
        """L1 · L2."""
        return Language(self._dfa.language_concatenation(self._same_alphabet(other)._dfa))

    def star(self) -> "Language":
        """Kleene star L*."""
        return Language(self._dfa.language_star())

    def plus(self) -> "Language":
        """L⁺ = L · L*."""
        return self.concatenate(self.star())

    def reverse(self) -> "Language":
        """Mirror language: the words of L read backwards."""
        return Language(self._dfa.reverse())

    def shuffle(self, other: "Language") -> "Language":
        """Shuffle: all the interleavings of a word of L1 and a word of L2."""
        return Language(self._dfa.language_shuffle(self._same_alphabet(other)._dfa))

    def complement(self) -> "Language":
        """Words over the alphabet that are not in L."""
        return Language(self._dfa.complement())

    def left_quotient(self, divisor: Union[str, "Language"]) -> "Language":
        """``u⁻¹ L`` for a word ``u``, or ``K⁻¹ L`` for a language ``K``: ``{v : u v in L}``."""
        if isinstance(divisor, Language):
            return Language(self._dfa.language_left_quotient(self._same_alphabet(divisor)._dfa))
        return Language(self._dfa.left_quotient_by_word(divisor))

    def right_quotient(self, divisor: Union[str, "Language"]) -> "Language":
        """``L u⁻¹`` for a word ``u``, or ``L K⁻¹`` for a language ``K``: ``{v : v u in L}``."""
        if isinstance(divisor, Language):
            return Language(self._dfa.language_right_quotient(self._same_alphabet(divisor)._dfa))
        return Language(self._dfa.right_quotient_by_word(divisor))

    __or__ = union
    __and__ = intersection
    __sub__ = difference
    __xor__ = symmetric_difference
    __add__ = concatenate
    __invert__ = complement

    # ------------------------------------------------------------------
    # Properties and relations
    # ------------------------------------------------------------------
    def is_empty(self) -> bool:
        """True if the language has no word."""
        return self._dfa.is_empty()

    def is_finite(self) -> bool:
        """True if the language has finitely many words."""
        return self._dfa.is_finite()

    def is_infinite(self) -> bool:
        """True if the language has infinitely many words."""
        return self._dfa.is_infinite()

    def is_universal(self) -> bool:
        """True if the language contains every word over its alphabet."""
        return self._dfa.is_universal()

    def is_subset(self, other: "Language") -> bool:
        """True if L1 ⊆ L2."""
        return self._dfa.language_subset(self._same_alphabet(other)._dfa)

    def is_disjoint(self, other: "Language") -> bool:
        """True if L1 ∩ L2 = ∅."""
        return self._dfa.language_disjoint(self._same_alphabet(other)._dfa)

    def __le__(self, other: "Language") -> bool:
        return self.is_subset(other)

    def __ge__(self, other: "Language") -> bool:
        return self._same_alphabet(other).is_subset(self)

    def _canonical(self):
        """Canonical description of the minimal DFA (the states are already numbered canonically)."""
        if self._canonical_form is None:
            dfa = self._dfa
            letters = tuple(sorted(dfa.input_symbols))
            rows = tuple(
                (
                    state in dfa.final_states,
                    tuple(dfa.transitions[state][letter] for letter in letters),
                )
                for state in sorted(dfa.states, key=lambda name: int(name[1:]))
            )
            object.__setattr__(self, "_canonical_form", (letters, rows))
        return self._canonical_form

    def __eq__(self, other) -> bool:
        """Equality of languages (same alphabet and same words)."""
        if not isinstance(other, Language):
            return NotImplemented
        return self._canonical() == other._canonical()

    def __hash__(self) -> int:
        return hash(self._canonical())

    # ------------------------------------------------------------------
    # Algebra
    # ------------------------------------------------------------------
    def nerode_classes(self):
        """Myhill-Nerode classes of the language (see ``ExtendedFA.myhill_nerode_classes``)."""
        return self._dfa.myhill_nerode_classes()

    def index(self) -> int:
        """Number of Myhill-Nerode classes (the number of states of the minimal DFA)."""
        return len(self._dfa.states)

    def syntactic_monoid(self):
        """The syntactic monoid of the language."""
        return self._dfa.syntactic_monoid()

    def __repr__(self) -> str:
        return f"Language(alphabet={sorted(self.alphabet)}, minimal_states={len(self._dfa.states)})"
