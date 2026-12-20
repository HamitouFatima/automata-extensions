"""Les exemples du dossier examples/ s'exécutent sans erreur et donnent les résultats annoncés."""

import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
SCRIPTS = sorted(p.name for p in EXAMPLES.glob("*.py") if p.name[0] in "0d")

EXPECTED = {
    "01_analyse_dfa.py": ["useful_states()                          {q0, q1, q2}", "q0 → q1 → q2 → q2 → accept",
                          "q0 -a-> q1 -b-> ✗ (blocked) : reject"],
    "02_analyse_nfa.py": ["{q0,q1} → {q0,q1} → {q0,q1} → {q1,q2} → accept", "complement() accepte 'aab'               False"],
    "03_operations_langages.py": ["['abc', 'acb', 'cab']", "['ab']"],
    "04_expressions_regulieres.py": ["(a|b)*abb|bb", "Glushkov : nombre d'états                6"],
    "05_grammaires.py": ["S ⇒ aSb ⇒ aaSbb ⇒ aabb", "(True, False)"],
    "06_algebre.py": ["indice de Nerode                         2", "est une congruence ?                     True"],
    "07_visualisation.py": ["digraph automaton {"],
    "08_simulateur.py": ["accept", "chemin acceptant"],
}


@pytest.mark.parametrize("name", SCRIPTS)
def test_example_runs(name, tmp_path):
    result = subprocess.run([sys.executable, name], cwd=EXAMPLES, capture_output=True, text=True,
                            encoding="utf-8", timeout=180)
    assert result.returncode == 0, result.stderr
    for line in EXPECTED.get(name, []):
        assert line in result.stdout, (name, line)


def test_examples_contain_no_absolute_path():
    for script in EXAMPLES.glob("*.py"):
        text = script.read_text(encoding="utf-8")
        assert "/home/" not in text and "C:\\" not in text and "/Users/" not in text, script.name
