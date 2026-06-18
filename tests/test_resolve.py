import pytest

from minutes import Store, legal_transition


def resolved_trio():
    s = Store()
    d = s.open("ship or hold?")
    a = s.commit(d, "a", "ship", "tests pass", context={})
    b = s.commit(d, "b", "hold", "flaky ci", context={})
    c = s.commit(d, "c", "hold longer", "no rollback plan", context={})
    return s, d, a, b, c


# --- legal transitions (I4) ---


def test_legal_transitions():
    assert legal_transition("live", "chosen")
    assert legal_transition("live", "abandoned")


def test_illegal_transitions():
    assert not legal_transition("chosen", "live")
    assert not legal_transition("abandoned", "live")
    assert not legal_transition("chosen", "abandoned")
    assert not legal_transition("live", "live")


# --- resolve behaviour ---


def test_resolve_chooses_one_abandons_siblings():
    s, d, a, b, c = resolved_trio()
    s.resolve(d, a)
    by_id = {f.id: f.status for f in s.forks(d)}
    assert by_id == {a: "chosen", b: "abandoned", c: "abandoned"}


def test_resolve_marks_deliberation_resolved():
    s, d, a, b, c = resolved_trio()
    s.resolve(d, a)
    assert s._deliberation_status(d) == "resolved"


def test_resolve_never_deletes():
    s, d, a, b, c = resolved_trio()
    s.resolve(d, a)
    assert len(s.forks(d)) == 3


def test_resolve_freezes_content():
    # I4: only status changes — every other field is frozen at commit.
    s, d, a, b, c = resolved_trio()
    before = {f.id: f for f in s.forks(d)}
    s.resolve(d, a)
    after = {f.id: f for f in s.forks(d)}
    for fid, old in before.items():
        new = after[fid]
        assert (new.author, new.position, new.justification, new.evidence, new.context) == (
            old.author, old.position, old.justification, old.evidence, old.context
        )


def test_cannot_resolve_twice():
    # re-resolving would demand a chosen -> live walk-back, which I4 forbids.
    s, d, a, b, c = resolved_trio()
    s.resolve(d, a)
    with pytest.raises(ValueError, match="already resolved"):
        s.resolve(d, b)


def test_resolve_rejects_foreign_chosen_fork():
    s, d, a, b, c = resolved_trio()
    other = s.open("other")
    x = s.commit(other, "x", "p", "w", context={})
    with pytest.raises(ValueError, match="not in this deliberation"):
        s.resolve(d, x)


def test_resolve_unknown_deliberation():
    s, d, a, b, c = resolved_trio()
    with pytest.raises(ValueError, match="no such deliberation"):
        s.resolve("dlb_ghost", a)


# --- dissent ---


def test_dissent_returns_abandoned_only():
    s, d, a, b, c = resolved_trio()
    s.resolve(d, a)
    got = {f.id for f in s.dissent(d)}
    assert got == {b, c}
