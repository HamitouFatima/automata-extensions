"""Tests du lot 6 (partie 2) : exports DOT, SVG, PDF, PNG et TikZ."""

import shutil

import pytest

from automata_extensions.fa import ExtendedDFA

needs_graphviz = pytest.mark.skipif(shutil.which("dot") is None, reason="Graphviz (dot) non installé")


# --- 40. DOT -------------------------------------------------------------------------------------
def test_dot_structure(dfa_chain):
    dot = dfa_chain.dot()
    assert dot.startswith("digraph automaton {") and dot.rstrip().endswith("}")
    assert dot.count("doublecircle") == 1                  # un seul état final
    assert dot.count("->") == 4                            # flèche d'entrée + 3 transitions
    assert 'label="b"' in dot


def test_dot_marks_every_final_state(dfa_prefix_closed):
    assert dfa_prefix_closed.dot().count("doublecircle") == 3


def test_dot_merges_parallel_edges():
    dfa = ExtendedDFA(states={"p", "q"}, input_symbols={"a", "b"},
                      transitions={"p": {"a": "q", "b": "q"}, "q": {}},
                      initial_state="p", final_states={"q"}, allow_partial=True)
    assert 'label="a, b"' in dfa.dot()


def test_dot_shows_epsilon(nfa_epsilon):
    assert 'label="ε"' in nfa_epsilon.dot()


def test_dot_escapes_quotes_in_state_names():
    dfa = ExtendedDFA(states={'q"0'}, input_symbols={"a"}, transitions={'q"0': {"a": 'q"0'}},
                      initial_state='q"0', final_states={'q"0'})
    assert 'q\\"0' in dfa.dot()


def test_dot_names_set_states_readably(nfa_ends_with_a):
    dot = nfa_ends_with_a.determinize().dot()
    assert "{p,q}" in dot and "{p}" in dot


def test_dot_of_empty_set_state(nfa_epsilon):
    assert "∅" in nfa_epsilon.determinize().dot()          # l'état puits


# --- 41. TikZ (sans Graphviz) -----------------------------------------------------------------------
def test_tikz_structure(dfa_chain):
    tikz = dfa_chain.tikz()
    assert "\\begin{tikzpicture}" in tikz and "\\end{tikzpicture}" in tikz
    assert tikz.count("\\node") == 3
    assert "state, initial" in tikz and "accepting" in tikz
    assert "[loop above]" in tikz                           # boucle sur q2
    assert tikz.count("{") == tikz.count("}")               # accolades équilibrées


def test_tikz_uses_bend_for_opposite_edges(dfa_ends_with_a):
    assert "[bend left]" in dfa_ends_with_a.tikz()           # s0 -> s1 et s1 -> s0


def test_tikz_standalone_document(dfa_chain):
    tikz = dfa_chain.tikz(standalone=True)
    assert tikz.startswith("\\documentclass")
    assert "\\usetikzlibrary{automata" in tikz
    assert tikz.rstrip().endswith("\\end{document}")


def test_tikz_escapes_latex_characters():
    dfa = ExtendedDFA(states={"q_0"}, input_symbols={"a"}, transitions={"q_0": {"a": "q_0"}},
                      initial_state="q_0", final_states={"q_0"})
    assert "q\\_0" in dfa.tikz()


def test_tikz_epsilon_label(nfa_epsilon):
    assert "\\varepsilon" in nfa_epsilon.tikz()


def test_tikz_places_inaccessible_states(dfa_messy):
    assert dfa_messy.tikz().count("\\node") == 5            # q3 inaccessible est dessiné aussi


# --- SVG / PDF / PNG (seulement si Graphviz est installé) --------------------------------------------
@needs_graphviz
def test_svg(dfa_chain):
    svg = dfa_chain.svg()
    assert "<svg" in svg and "</svg>" in svg


@needs_graphviz
def test_pdf_and_png_are_real_files(dfa_chain):
    assert dfa_chain.pdf().startswith(b"%PDF")
    assert dfa_chain.png().startswith(b"\x89PNG")


@needs_graphviz
def test_svg_of_determinised_automaton(nfa_ends_with_a):
    assert "<svg" in nfa_ends_with_a.determinize().svg()


# --- save ---------------------------------------------------------------------------------------------------
def test_save_dot_and_tex(dfa_chain, tmp_path):
    dfa_chain.save(tmp_path / "automate.dot")
    dfa_chain.save(tmp_path / "automate.tex")
    assert (tmp_path / "automate.dot").read_text(encoding="utf-8").startswith("digraph")
    assert (tmp_path / "automate.tex").read_text(encoding="utf-8").startswith("\\documentclass")


@needs_graphviz
def test_save_svg_and_pdf(dfa_chain, tmp_path):
    dfa_chain.save(tmp_path / "automate.svg")
    dfa_chain.save(tmp_path / "automate.pdf")
    assert "<svg" in (tmp_path / "automate.svg").read_text(encoding="utf-8")
    assert (tmp_path / "automate.pdf").read_bytes().startswith(b"%PDF")


def test_save_unknown_extension(dfa_chain, tmp_path):
    with pytest.raises(ValueError):
        dfa_chain.save(tmp_path / "automate.xyz")


def test_exports_do_not_modify_the_automaton(dfa_chain):
    dfa_chain.dot()
    dfa_chain.tikz()
    assert len(dfa_chain.states) == 3
