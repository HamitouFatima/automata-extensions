from automata_extensions.fa import ExtendedDFA


# --- Complétude ---

def test_is_complete(dfa_messy, dfa_empty_language):
    assert not dfa_messy.is_complete()
    assert dfa_empty_language.is_complete()


# --- Complétion ---

def test_complete_adds_a_sink(dfa_messy):
    completed = dfa_messy.complete()

    assert isinstance(completed, ExtendedDFA)
    assert completed.is_complete()
    assert len(completed.states) == 6
    assert "sink" in completed.states
    assert completed.transitions["q1"]["b"] == "sink"
    assert completed.accepts_input("aaa")
    assert not completed.accepts_input("b")
    assert len(dfa_messy.states) == 5


def test_complete_returns_same_automaton_if_already_complete(dfa_empty_language):
    assert dfa_empty_language.complete() is dfa_empty_language


def test_complete_picks_a_fresh_sink_name():
    dfa = ExtendedDFA(
        states={"sink", "p"},
        input_symbols={"a", "b"},
        transitions={
            "sink": {"a": "p", "b": "p"},
            "p": {"a": "sink"}
        },
        initial_state="p",
        final_states={"sink"},
        allow_partial=True,
    )

    completed = dfa.complete()

    assert "sink_1" in completed.states
    assert completed.is_complete()


def test_complete_nfa(nfa_epsilon):
    completed = nfa_epsilon.complete()

    assert completed.is_complete()
    assert completed.accepts_input("a")
    assert not completed.accepts_input("aa")


# --- Complément ---

def test_complement(dfa_messy):
    complement = dfa_messy.complement()

    assert complement.accepts_input("b")
    assert complement.accepts_input("ab")
    assert not complement.accepts_input("aaa")
    assert complement.complement().accepts_input("aaa")
    assert len(dfa_messy.states) == 5
