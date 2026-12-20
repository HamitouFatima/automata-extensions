"""Génère les schémas d'automates du README (nécessite Graphviz : programme `dot`).

Lancer depuis n'importe quel dossier :   python scripts/generate_schemas.py
Les fichiers sont écrits dans docs/schemas/ (.svg, .dot et .tex pour TikZ),
à côté de ce script, quel que soit le dossier courant.
"""

from pathlib import Path

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.regex import parse

SORTIE = Path(__file__).resolve().parents[1] / "docs" / "schemas"


def build_automata():
    """Les automates dessinés, par nom de fichier."""
    # DFA avec un état inaccessible (q3) et un état mort (q4)
    dfa = ExtendedDFA(
        states={"q0", "q1", "q2", "q3", "q4"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "q4"},
            "q1": {"a": "q2"},
            "q2": {"a": "q2"},
            "q3": {"a": "q2"},
            "q4": {"a": "q4"},
        },
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )

    # NFA avec une ε-transition : mots a^n b^+ (n >= 0)
    nfa = ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"": {"q1"}, "a": {"q0"}}, "q1": {"b": {"q1", "q2"}}, "q2": {}},
        initial_state="q0",
        final_states={"q2"},
    )

    # Deux petits DFA pour illustrer les opérations (alphabet {a, b})
    mot_ab = ExtendedDFA(            # langage {ab}
        states={"p0", "p1", "p2"},
        input_symbols={"a", "b"},
        transitions={"p0": {"a": "p1"}, "p1": {"b": "p2"}, "p2": {}},
        initial_state="p0",
        final_states={"p2"},
        allow_partial=True,
    )
    finit_par_a = ExtendedDFA(       # mots qui se terminent par a
        states={"s0", "s1"},
        input_symbols={"a", "b"},
        transitions={"s0": {"a": "s1", "b": "s0"}, "s1": {"a": "s1", "b": "s0"}},
        initial_state="s0",
        final_states={"s1"},
    )

    return {
        "dfa_original": dfa,                    # avec q3 inaccessible et q4 mort
        "dfa_emonde": dfa.trim(),  # états utiles seulement
        "dfa_complet": dfa.complete(),          # ajout de l'état puits
        "dfa_minimal": dfa.minimize(),  # états équivalents fusionnés
        "nfa_original": nfa,                    # avec une ε-transition
        "nfa_determinise": nfa.determinize(),  # : construction des sous-ensembles
        "nfa_miroir": nfa.reverse(),  # : langage miroir
        "operation_concatenation": mot_ab.language_concatenation(finit_par_a),
        "operation_etoile": mot_ab.language_star(),
        "operation_union": mot_ab.language_union(finit_par_a).minimize(),
        "operation_quotient_gauche": finit_par_a.left_quotient_by_word("b"),
        "regex_thompson": parse("a(b|c)*").to_nfa(),                             # : Thompson
        "regex_derivees": parse("(a|b)*abb").to_dfa(),  # : dérivées
        "operation_shuffle": parse("ab").to_dfa("abc").language_shuffle(parse("c").to_dfa("abc")),
        "regex_glushkov": parse("(a|b)*abb").to_glushkov_nfa(),
    }


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    for nom, automate in build_automata().items():
        for extension in (".dot", ".svg", ".tex"):
            automate.save(SORTIE / f"{nom}{extension}")
        print("écrit :", SORTIE / f"{nom}.svg")


if __name__ == "__main__":
    main()
