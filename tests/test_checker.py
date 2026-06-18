from dataclasses import replace

from minutes import Store, closed_context_violations, is_closed
from minutes.ids import new, FORK


def test_clean_context_passes():
    s = Store()
    d = s.open("t")
    fid = s.commit(d, "a", "p", "w", context={"turn": 1, "notes": ["self-contained"]})
    [f] = s.forks(d)
    assert is_closed(f)
    assert closed_context_violations(f) == []


def test_own_ids_are_allowed():
    s = Store()
    d = s.open("t")
    fid = s.commit(d, "a", "p", "w", context={"self": "placeholder", "delib": "placeholder"})
    # rewrite context to reference the fork's own id and deliberation id.
    f = s._get_fork(fid)
    own = replace(f, context={"self": f.id, "delib": f.deliberation_id})
    assert is_closed(own)


def test_foreign_id_is_a_violation():
    s = Store()
    d = s.open("t")
    foreign = new(FORK)
    fid = s.commit(d, "a", "p", "w", context={"depends_on": foreign})
    [f] = s.forks(d)
    assert not is_closed(f)
    assert closed_context_violations(f) == [foreign]


def test_finds_ids_nested_anywhere():
    s = Store()
    d = s.open("t")
    foreign = new(FORK)
    fid = s.commit(d, "a", "p", "w", context={"deep": {"list": [{"ref": foreign}]}})
    [f] = s.forks(d)
    assert closed_context_violations(f) == [foreign]
