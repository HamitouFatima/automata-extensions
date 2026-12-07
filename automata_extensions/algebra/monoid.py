"""The syntactic monoid of a regular language."""

from dataclasses import dataclass
from typing import FrozenSet, Tuple

EPSILON = "ε"


@dataclass(frozen=True)
class SyntacticMonoid:
    """The syntactic monoid of a language, given by its multiplication table.

    It is the transition monoid of the minimal complete DFA: each word w acts
    on the states as a transformation, and two words are identified when they
    act in the same way. An element is named by its shortest word (``ε`` for
    the identity). The product of two elements is the class of the
    concatenation of their words.
    """

    letters: Tuple[str, ...]                       # the alphabet, sorted
    elements: Tuple[str, ...]                      # shortest representatives; elements[0] is the identity ``ε``
    table: Tuple[Tuple[int, ...], ...]             # table[i][j] = index of elements[i] . elements[j]
    accepting: FrozenSet[int]                      # indices of the elements whose words belong to the language
    generators: Tuple[int, ...]                    # generators[k] = index of the element of letters[k]

    # ------------------------------------------------------------------
    # Basic access
    # ------------------------------------------------------------------
    @property
    def size(self) -> int:
        """Number of elements."""
        return len(self.elements)

    @property
    def identity(self) -> str:
        """The neutral element (the class of the empty word)."""
        return self.elements[0]

    def _index_of(self, word: str) -> int:
        """Index of the class of ``word`` (letters are read left to right)."""
        index = 0
        for letter in word:
            if letter == EPSILON:
                continue
            if letter not in self.letters:
                raise ValueError(f"symbol {letter!r} is not in the alphabet")
            index = self.table[index][self.generators[self.letters.index(letter)]]
        return index

    def class_of(self, word: str) -> str:
        """The shortest word equivalent to ``word`` (its name in the monoid)."""
        return self.elements[self._index_of(word)]

    def multiply(self, left: str, right: str) -> str:
        """Product of two elements: the class of the concatenation of two words."""
        return self.elements[self.table[self._index_of(left)][self._index_of(right)]]

    def contains(self, word: str) -> bool:
        """True if ``word`` belongs to the language (the monoid recognises it)."""
        return self._index_of(word) in self.accepting

    def accepting_elements(self) -> Tuple[str, ...]:
        """The elements that correspond to words of the language."""
        return tuple(self.elements[i] for i in sorted(self.accepting))

    # ------------------------------------------------------------------
    # Algebraic properties
    # ------------------------------------------------------------------
    def idempotents(self) -> Tuple[str, ...]:
        """The elements e with e . e = e."""
        return tuple(self.elements[i] for i in range(self.size) if self.table[i][i] == i)

    def is_commutative(self) -> bool:
        """True if x . y = y . x for all elements."""
        return all(self.table[i][j] == self.table[j][i] for i in range(self.size) for j in range(i))

    def is_group(self) -> bool:
        """True if every element has an inverse (each row of the table contains the identity)."""
        return all(0 in self.table[i] for i in range(self.size))

    def is_aperiodic(self) -> bool:
        """True if every element x satisfies x^n = x^(n+1) for some n.

        By Schützenberger's theorem this means the language is *star-free*
        (it can be written without the star using union, complement and
        concatenation). ``(aa)*`` is the classical non-example.
        """
        for start in range(self.size):
            seen = []
            power = start
            while power not in seen:
                seen.append(power)
                power = self.table[power][start]
            # the sequence x, x^2, x^3... enters a cycle: aperiodic iff the cycle has length 1
            if len(seen) - seen.index(power) != 1:
                return False
        return True

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------
    def format_table(self) -> str:
        """The multiplication table as text (row element times column element)."""
        width = max(len(name) for name in self.elements)
        header = " " * width + " | " + " ".join(name.ljust(width) for name in self.elements)
        lines = [header, "-" * width + "-+-" + "-" * len(" ".join(name.ljust(width) for name in self.elements))]
        for i, name in enumerate(self.elements):
            cells = " ".join(self.elements[self.table[i][j]].ljust(width) for j in range(self.size))
            lines.append(name.ljust(width) + " | " + cells)
        return "\n".join(line.rstrip() for line in lines)
