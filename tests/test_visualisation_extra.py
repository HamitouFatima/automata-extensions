"""Tests : dessin SVG sans Graphviz, compilation LaTeX du TikZ, schémas de docs/schemas."""

import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_builtin_svg_matches_automaton(dfa_messy):
    svg = dfa_messy.svg(engine="builtin")
    assert svg.count('class="node"') == len(dfa_messy.states)
    assert svg.count('class="edge"') == 6            # one edge per (source, target) pair
    assert svg.count("<circle") == len(dfa_messy.states) + 1   # + the inner circle of the final state
    for state in dfa_messy.states:
        assert f">{state}</text>" in svg
    assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>")


def test_svg_engines(monkeypatch, dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.svg(engine="magic")
    import automata_extensions.fa.mixins.visualisation as visualisation

    monkeypatch.setattr(visualisation.shutil, "which", lambda _name: None)
    monkeypatch.setattr(visualisation, "run_graphviz", lambda *_a: (_ for _ in ()).throw(RuntimeError("Graphviz introuvable")))
    assert "<svg" in dfa_chain.svg(engine="auto")
    with pytest.raises(RuntimeError):
        dfa_chain.svg()


def test_dot_matches_automaton(dfa_messy, nfa_epsilon):
    for automaton in (dfa_messy, nfa_epsilon):
        dot = automaton.dot()
        assert len(re.findall(r"^  n\d+ \[label=", dot, re.M)) == len(automaton.states)
        assert dot.count("doublecircle") == len(automaton.final_states)
    assert 'label="ε"' in nfa_epsilon.dot()


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="pdflatex non installé")
def test_tikz_compiles(tmp_path, dfa_messy, nfa_epsilon):
    for name, automaton in (("dfa", dfa_messy), ("nfa", nfa_epsilon)):
        source = tmp_path / f"{name}.tex"
        automaton.save(source)
        result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", source.name],
                                cwd=tmp_path, capture_output=True, timeout=120)
        assert result.returncode == 0, result.stdout.decode(errors="replace")[-800:]
        assert (tmp_path / f"{name}.pdf").exists()


@pytest.mark.skipif(shutil.which("dot") is None, reason="Graphviz non installé")
def test_graphviz_exports(tmp_path, dfa_messy):
    for suffix, magic in ((".svg", b"<?xml"), (".pdf", b"%PDF"), (".png", b"\x89PNG")):
        target = tmp_path / f"a{suffix}"
        dfa_messy.save(target)
        assert target.read_bytes().startswith(magic)


def load_generator():
    spec = importlib.util.spec_from_file_location("generate_schemas", ROOT / "scripts" / "generate_schemas.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_committed_schemas_match_the_real_automata(tmp_path):
    """docs/schemas/*.dot and *.tex are exactly what the code produces today."""
    generator = load_generator()
    automata = generator.build_automata()
    assert len(automata) >= 13
    for name, automaton in automata.items():
        assert (ROOT / "docs" / "schemas" / f"{name}.dot").read_text(encoding="utf-8") == automaton.dot(), name
        assert (ROOT / "docs" / "schemas" / f"{name}.tex").read_text(encoding="utf-8") == automaton.tikz(standalone=True), name
        committed_svg = (ROOT / "docs" / "schemas" / f"{name}.svg").read_text(encoding="utf-8")
        assert committed_svg.count('class="node"') == len(automaton.states) + 1, name   # + start point
