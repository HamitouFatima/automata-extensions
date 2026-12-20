"""Chaque bloc ```python du README s'exécute (et les assertions implicites `# True` sont vérifiées à la main
dans la relecture) ; chaque méthode citée dans le README existe."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
BLOCKS = re.findall(r"```python\n(.*?)```", README, re.S)


@pytest.mark.parametrize("index", range(len(BLOCKS)))
def test_readme_block_runs(index, tmp_path):
    result = subprocess.run([sys.executable, "-c", BLOCKS[index]], cwd=tmp_path, capture_output=True,
                            text=True, encoding="utf-8", timeout=120)
    assert result.returncode == 0, result.stderr


def test_no_stale_announcements():
    for word in ("à venir", "lot ultérieur", "TODO", "bientôt"):
        assert word not in README


def test_documented_methods_exist():
    from automata_extensions import ExtendedDFA, Grammar, Language, parse

    for name in re.findall(r"`(?:dfa|nfa|g|L1|r)\.(\w+)\(", README):
        assert any(hasattr(cls, name) for cls in (ExtendedDFA, Grammar, Language, type(parse("a")))), name
