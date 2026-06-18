import pytest

from minutes import Store, is_closed


def test_resume_assembles_from_the_record():
    s = Store()
    d = s.open("ship or hold?")
    fid = s.commit(d, "b", "hold", "ci is flaky", evidence=["run-92 failed"],
                   context={"turn": 3, "open_questions": ["rollback?"]})
    p = s.resume(fid)
    assert p.fork_id == fid
    assert p.task == "ship or hold?"
    assert p.author == "b"
    assert p.position == "hold"
    assert p.justification == "ci is flaky"
    assert p.evidence == ["run-92 failed"]
    assert p.context == {"turn": 3, "open_questions": ["rollback?"]}


def test_resume_text_carries_the_argument():
    s = Store()
    d = s.open("ship or hold?")
    fid = s.commit(d, "b", "hold", "ci is flaky", context={})
    text = s.resume(fid).text
    assert "ship or hold?" in text
    assert "hold" in text
    assert "ci is flaky" in text


def test_resume_a_dissenting_fork_after_resolution():
    # the point of the store: re-enter a minority fork the council abandoned.
    s = Store()
    d = s.open("ship or hold?")
    a = s.commit(d, "a", "ship", "tests pass", context={})
    b = s.commit(d, "b", "hold", "ci is flaky", context={"turn": 3})
    s.resolve(d, a)
    [dissenter] = s.dissent(d)
    p = s.resume(dissenter.id)
    assert p.position == "hold"
    assert p.context == {"turn": 3}


def test_resume_stays_within_closed_context():
    # I2: a resumed fork's record references nothing outside itself.
    s = Store()
    d = s.open("t")
    fid = s.commit(d, "a", "p", "w", context={"turn": 1})
    assert is_closed(s._get_fork(fid))


def test_resume_unknown_fork():
    s = Store()
    with pytest.raises(ValueError, match="no such fork"):
        s.resume("frk_ghost")
