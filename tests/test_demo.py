from minutes import Store, is_closed
from minutes.cli import main
from minutes.demo import render, run_demo


def test_e2e_deliberate_resolve_dissent_resume_second_outcome():
    # the M6 gate, end to end.
    result = run_demo()

    # deliberate -> resolve: the council chose one position.
    assert result.first_choice == "ship"
    # query dissent: the minority was preserved.
    assert result.dissent == ["hold"]
    # resume the minority from its record alone.
    assert result.resumed.position == "hold"
    # second outcome: re-entered, the decision genuinely changed.
    assert result.second_choice == "hold"
    assert result.changed


def test_demo_resumed_fork_is_closed():
    # the resumed minority re-enters from a self-contained record.
    s = Store()
    result = run_demo(s)
    minority = s._get_fork(result.resumed.fork_id)
    assert is_closed(minority)


def test_render_states_the_outcome_changed():
    text = render(run_demo())
    assert "second outcome: hold" in text
    assert "changed the decision" in text


def test_cli_demo_runs(capsys):
    rc = main(["demo"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "deliberation demo" in out
    assert "hold" in out
