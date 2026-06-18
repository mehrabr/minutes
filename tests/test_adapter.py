from minutes import (
    MockLLM,
    Store,
    is_closed,
    rigged_agreement,
    rigged_disagreement,
)
from minutes.adapter import deliberate, same_position
from minutes.llm import Candidate


def test_same_position_normalizes():
    a = Candidate("x", " Ship It ", "w")
    b = Candidate("y", "ship   it", "w")
    c = Candidate("z", "hold", "w")
    assert same_position(a, b)
    assert not same_position(a, c)


# --- the M5 gate, both halves ---


def test_rigged_disagreement_lands_as_queryable_dissent():
    s = Store()
    llm = MockLLM({"[contested]": rigged_disagreement()})
    d = deliberate(s, llm, "deploy now? [contested]")

    dissent = s.dissent(d)
    assert [f.position for f in dissent] == ["hold"]
    assert dissent[0].justification.startswith("ci flaked")

    # the one-line demo query reaches the same dissent.
    rows = s.con.execute(
        "SELECT position, justification FROM fork "
        "WHERE deliberation_id = ? AND status = 'abandoned'",
        [d],
    ).fetchall()
    assert rows == [("hold", "ci flaked twice this week and no rollback was rehearsed")]


def test_rigged_agreement_produces_no_dissent():
    s = Store()
    llm = MockLLM({"[unanimous]": rigged_agreement()})
    d = deliberate(s, llm, "deploy now? [unanimous]")

    assert s.dissent(d) == []
    forks = s.forks(d)
    assert len(forks) == 1
    assert forks[0].status == "chosen"


def test_agreeing_candidates_merge_into_one_fork():
    s = Store()
    llm = MockLLM({"[contested]": rigged_disagreement()})
    d = deliberate(s, llm, "deploy now? [contested]")

    forks = s.forks(d)
    assert len(forks) == 2  # ship + hold, not three rows
    [chosen] = [f for f in forks if f.status == "chosen"]
    assert chosen.position == "ship"
    assert chosen.context["backed_by"] == ["scout", "builder"]


def test_dissent_fork_is_re_enterable_and_closed():
    s = Store()
    llm = MockLLM({"[contested]": rigged_disagreement()})
    d = deliberate(s, llm, "deploy now? [contested]")

    [dissenter] = s.dissent(d)
    assert is_closed(dissenter)
    prompt = s.resume(dissenter.id)
    assert "hold" in prompt.text


def test_unscripted_task_is_rejected():
    s = Store()
    llm = MockLLM({"[contested]": rigged_disagreement()})
    try:
        deliberate(s, llm, "deploy now? [missing]")
        assert False, "expected a failure for an unscripted task"
    except ValueError as e:
        assert "no scripted response" in str(e)
