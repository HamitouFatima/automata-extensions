"""Fonctions utilitaires partagées par les tests (oracles par force brute)."""

import itertools
import random
from typing import FrozenSet, Iterator

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def words(length: int, alphabet: str = "ab") -> Iterator[str]:
    """Tous les mots de longueur au plus ``length``, du plus court au plus long."""
    for size in range(length + 1):
        for letters in itertools.product(alphabet, repeat=size):
            yield "".join(letters)


def language_of(automaton, length: int = 6, alphabet: str = "ab") -> FrozenSet[str]:
    """Les mots de longueur <= ``length`` acceptés par l'automate (oracle : accepts_input)."""
    return frozenset(w for w in words(length, alphabet) if automaton.accepts_input(w))


def random_dfa(rng: random.Random, partial: bool = False, alphabet: str = "ab") -> ExtendedDFA:
    """DFA aléatoire de 1 à 5 états (éventuellement partiel)."""
    states = [f"s{i}" for i in range(rng.randint(1, 5))]
    transitions = {}
    for state in states:
        row = {}
        for letter in alphabet:
            if partial and rng.random() < 0.3:
                continue
            row[letter] = rng.choice(states)
        transitions[state] = row
    return ExtendedDFA(
        states=set(states),
        input_symbols=set(alphabet),
        transitions=transitions,
        initial_state="s0",
        final_states={s for s in states if rng.random() < 0.4},
        allow_partial=partial,
    )


def random_nfa(rng: random.Random, epsilon: bool = True, alphabet: str = "ab") -> ExtendedNFA:
    """NFA aléatoire de 1 à 5 états, avec ou sans ε-transitions."""
    states = [f"s{i}" for i in range(rng.randint(1, 5))]
    transitions = {}
    for state in states:
        row = {}
        for letter in list(alphabet) + ([""] if epsilon else []):
            if rng.random() < (0.35 if letter else 0.2):
                row[letter] = frozenset(rng.sample(states, rng.randint(1, min(2, len(states)))))
        transitions[state] = row
    return ExtendedNFA(
        states=set(states),
        input_symbols=set(alphabet),
        transitions=transitions,
        initial_state="s0",
        final_states={s for s in states if rng.random() < 0.4},
    )


def random_automaton(rng: random.Random):
    """Un DFA complet, un DFA partiel ou un ε-NFA, au hasard."""
    kind = rng.choice(["dfa", "partial", "nfa"])
    if kind == "dfa":
        return random_dfa(rng)
    if kind == "partial":
        return random_dfa(rng, partial=True)
    return random_nfa(rng)
