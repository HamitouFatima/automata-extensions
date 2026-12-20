"""Tests : run() (exécution détaillée) et animate() (simulateur HTML)."""

import json
import random
import re
import shutil

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA
from automata_extensions.regex import parse
from helpers import random_automaton, words


# --- run() -----------------------------------------------------------------------------------
def test_run_on_dfa_accepted(dfa_chain):
    execution = dfa_chain.run("aba")
    assert execution.accepted and execution.verdict == "accept"
    assert execution.path == ("q0", "q1", "q2", "q2")
    assert str(execution) == "q0 → q1 → q2 → q2 → accept"
    assert execution.describe() == "q0 -a-> q1 -b-> q2 -a-> q2 : accept"
    assert execution.blocked_at is None


def test_run_on_dfa_rejected_not_final(dfa_chain):
    execution = dfa_chain.run("a")
    assert not execution.accepted and execution.blocked_at is None
    assert str(execution) == "q0 → q1 → reject"
    assert execution.path == ("q0", "q1")


def test_run_blocked_on_partial_dfa(dfa_chain):
    execution = dfa_chain.run("bb")
    assert not execution.accepted and execution.blocked_at == 0
    assert str(execution) == "q0 → ✗ → reject"
    assert execution.configurations[-1] == frozenset()
    assert execution.describe() == "q0 -b-> ✗ (blocked) : reject"


def test_run_empty_word(dfa_chain, dfa_ends_with_a):
    assert str(dfa_chain.run("")) == "q0 → reject"
    accepting_empty = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}},
                                  initial_state="q", final_states={"q"})
    assert accepting_empty.run("").accepted


def test_run_on_nfa_shows_active_sets(nfa_ends_with_a):
    execution = nfa_ends_with_a.run("ba")
    assert execution.accepted and not execution.deterministic
    assert all(isinstance(configuration, frozenset) for configuration in execution.configurations)
    assert execution.path[0] == nfa_ends_with_a.initial_state
    assert execution.path[-1] in nfa_ends_with_a.final_states


def test_run_follows_epsilon_edges(nfa_epsilon):
    execution = nfa_epsilon.run("a")
    assert execution.accepted
    assert execution.configurations[0] == frozenset({"q0", "q1"})      # closure of the initial state
    assert execution.path == ("q0", "q1", "q2")                         # the ε-step is part of the path


def test_run_steps_property(dfa_chain):
    steps = dfa_chain.run("ab").steps
    assert steps == ((frozenset({"q0"}), "a", frozenset({"q1"})), (frozenset({"q1"}), "b", frozenset({"q2"})))


def test_run_rejects_unknown_symbol(dfa_chain):
    with pytest.raises(ValueError, match="alphabet"):
        dfa_chain.run("abc")


def test_run_unsupported_on_gnfa(nfa_ends_with_a):
    with pytest.raises(NotImplementedError):
        nfa_ends_with_a.to_gnfa().run("a")


def test_run_does_not_modify_automaton(dfa_chain):
    before = repr(dfa_chain.transitions), dfa_chain.states
    dfa_chain.run("aba")
    assert (repr(dfa_chain.transitions), dfa_chain.states) == before


@pytest.mark.parametrize("seed", range(60))
def test_run_agrees_with_accepts_input(seed):
    rng = random.Random(seed)
    automaton = random_automaton(rng)
    for word in words(5):
        execution = automaton.run(word)
        assert execution.accepted == automaton.accepts_input(word), word
        if execution.accepted:             # the path is a real accepting path
            assert execution.path[0] == automaton.initial_state
            assert execution.path[-1] in automaton.final_states
        # trace() (library stepwise reading) gives the same configurations while not blocked
        assert [c for c in execution.configurations if c] == [
            c if isinstance(c, frozenset) else frozenset({c}) for c in automaton.trace(word)
        ][: len([c for c in execution.configurations if c])]


# --- animate() --------------------------------------------------------------------------------
def extract_data(page):
    match = re.search(r'<script type="application/json" id="automaton-data">(.*?)</script>', page, re.S)
    return json.loads(match.group(1))


@pytest.fixture(params=["builtin", "auto"])
def engine(request):
    if request.param == "auto" and shutil.which("dot") is None:
        pytest.skip("Graphviz non installé")
    return request.param


def test_animate_is_self_contained(dfa_chain, engine):
    page = dfa_chain.animate("aba", engine=engine)
    assert page.startswith("<!DOCTYPE html>") and "</html>" in page
    assert "<svg" in page and "automaton-data" in page
    assert 'value="aba"' in page
    assert "http://" not in page.replace("http://www.w3.org/", "")      # no external resource
    assert "<script src" not in page and "<link " not in page


def test_animate_embeds_the_automaton(dfa_chain, engine):
    data = extract_data(dfa_chain.animate(engine=engine))
    assert sorted(state["label"] for state in data["states"]) == ["q0", "q1", "q2"]
    assert len(data["edges"]) == 3 and data["alphabet"] == ["a", "b"]
    labels = {state["id"]: state["label"] for state in data["states"]}
    assert labels[data["initial"]] == "q0"
    assert [labels[state] for state in data["finals"]] == ["q2"]


def test_animate_marks_epsilon_edges_with_empty_label(nfa_epsilon):
    data = extract_data(nfa_epsilon.animate(engine="builtin"))
    assert any(symbol == "" for _s, symbol, _t in data["edges"])


def test_animate_writes_file(tmp_path, dfa_chain):
    target = tmp_path / "sim.html"
    page = dfa_chain.animate("ab", path=target, engine="builtin")
    assert target.read_text(encoding="utf-8") == page


def test_save_html(tmp_path, dfa_chain):
    target = tmp_path / "automate.html"
    dfa_chain.save(target)
    assert "<svg" in target.read_text(encoding="utf-8")


def test_animate_rejects_word_outside_alphabet(dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.animate("abc", engine="builtin")


def test_animate_rejects_unknown_engine(dfa_chain):
    with pytest.raises(ValueError):
        dfa_chain.animate(engine="magic")


def test_animate_escapes_html_and_scripts():
    dfa = ExtendedDFA(
        states={"</script><b>", "q&1"}, input_symbols={"a"},
        transitions={"</script><b>": {"a": "q&1"}, "q&1": {"a": "q&1"}},
        initial_state="</script><b>", final_states={"q&1"})
    page = dfa.animate("a", title="<img src=x onerror=alert(1)>", engine="builtin")
    assert "<img src=x" not in page and "&lt;img" in page
    assert page.count("</script>") == 2                      # the two real script tags only
    assert {state["label"] for state in extract_data(page)["states"]} == {"</script><b>", "q&1"}


def test_animate_works_without_graphviz(monkeypatch, dfa_chain):
    import automata_extensions.fa.mixins.simulation as simulation

    def broken(*_args, **_kwargs):
        raise RuntimeError("Graphviz introuvable")

    monkeypatch.setattr(simulation, "run_graphviz", broken)
    assert "<svg" in dfa_chain.animate("ab")                  # engine="auto" falls back to the built-in drawing
    with pytest.raises(RuntimeError):
        dfa_chain.animate("ab", engine="graphviz")


def test_animate_unsupported_on_gnfa(nfa_ends_with_a):
    with pytest.raises(NotImplementedError):
        nfa_ends_with_a.to_gnfa().animate()


# --- the JavaScript, in a real browser (skipped when Playwright / Chromium are missing) -------
@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        try:
            instance = playwright.chromium.launch()
        except Exception as error:                              # browser binary not installed
            pytest.skip(f"Chromium indisponible : {error}")
        yield instance
        instance.close()


@pytest.mark.parametrize("engine_name", ["builtin", "auto"])
def test_simulator_page_in_browser(browser, tmp_path, engine_name):
    if engine_name == "auto" and shutil.which("dot") is None:
        pytest.skip("Graphviz non installé")
    nfa = parse("a*b|ab").to_nfa("ab")
    path = tmp_path / "page.html"
    nfa.animate("aab", path=path, engine=engine_name)
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(path.as_uri())
    assert "Configuration initiale" in page.inner_text("#status")
    page.click("#next")
    assert page.evaluate("document.querySelectorAll('g.node.current').length") >= 1
    assert page.evaluate("document.querySelectorAll('g.edge.active').length") >= 1
    page.click("#last")
    assert "accepté" in page.inner_text("#status")
    assert page.evaluate("document.querySelectorAll('g.node.accept').length") == 1
    page.click("#prev")
    assert page.is_enabled("#next")
    page.fill("#word", "ba")
    page.click("#load")
    page.click("#last")
    assert "rejeté" in page.inner_text("#status")
    page.fill("#word", "abc")
    page.click("#load")
    assert "alphabet" in page.inner_text("#error")
    page.fill("#word", "ab")
    page.click("#load")
    page.click("#play")
    page.wait_for_function("document.getElementById('status').textContent.includes('accepté')", timeout=8000)
    assert errors == []
    page.close()
