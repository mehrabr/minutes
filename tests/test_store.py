import pytest

from minutes import Store


def fresh():
    return Store()


# --- M1 / I1: completeness ---


def test_commit_then_retrieve_all():
    s = fresh()
    d = s.open("ship or hold?")
    made = [
        s.commit(d, author=f"agent-{i}", position=f"p{i}", justification="because",
                 context={"turn": i})
        for i in range(20)
    ]
    got = {f.id for f in s.forks(d)}
    assert got == set(made)
    assert len(made) == 20


def test_commit_round_trips_content():
    s = fresh()
    d = s.open("t")
    fid = s.commit(d, author="a", position="pos", justification="why",
                   evidence=["ref-1"], context={"k": "v"})
    [f] = s.forks(d)
    assert f.id == fid
    assert (f.author, f.position, f.justification) == ("a", "pos", "why")
    assert f.evidence == ["ref-1"]
    assert f.context == {"k": "v"}
    assert f.status == "live"


def test_forks_filtered_by_status():
    s = fresh()
    d = s.open("t")
    s.commit(d, "a", "p", "w", context={})
    assert len(s.forks(d, status="live")) == 1
    assert s.forks(d, status="chosen") == []


def test_commit_requires_existing_deliberation():
    s = fresh()
    with pytest.raises(ValueError):
        s.commit("dlb_nope", "a", "p", "w", context={})


def test_commit_requires_context():
    s = fresh()
    d = s.open("t")
    with pytest.raises(ValueError):
        s.commit(d, "a", "p", "w")


# --- M2 / I3: DAG integrity ---


def _three_forks(s):
    d = s.open("t")
    a = s.commit(d, "a", "pa", "w", context={})
    b = s.commit(d, "b", "pb", "w", context={})
    c = s.commit(d, "c", "pc", "w", context={})
    return d, a, b, c


def test_link_and_log():
    s = fresh()
    d, a, b, c = _three_forks(s)
    s.link(a, b, "refines")
    s.link(b, c, "rebuts")
    dag = s.log(d)
    assert len(dag.nodes) == 3
    assert {(e.parent_id, e.child_id, e.relation) for e in dag.edges} == {
        (a, b, "refines"),
        (b, c, "rebuts"),
    }


def test_self_loop_rejected():
    s = fresh()
    d, a, b, c = _three_forks(s)
    with pytest.raises(ValueError):
        s.link(a, a, "forks")


def test_direct_cycle_rejected():
    s = fresh()
    d, a, b, c = _three_forks(s)
    s.link(a, b, "refines")
    with pytest.raises(ValueError, match="cycle"):
        s.link(b, a, "refines")


def test_indirect_cycle_rejected():
    s = fresh()
    d, a, b, c = _three_forks(s)
    s.link(a, b, "refines")
    s.link(b, c, "refines")
    with pytest.raises(ValueError, match="cycle"):
        s.link(c, a, "refines")


def test_dangling_edge_rejected():
    s = fresh()
    d, a, b, c = _three_forks(s)
    with pytest.raises(ValueError, match="dangling"):
        s.link(a, "frk_ghost", "forks")


def test_cross_deliberation_edge_rejected():
    s = fresh()
    d1, a, b, c = _three_forks(s)
    d2 = s.open("other")
    x = s.commit(d2, "x", "px", "w", context={})
    with pytest.raises(ValueError, match="one deliberation"):
        s.link(a, x, "forks")


def test_unknown_relation_rejected():
    s = fresh()
    d, a, b, c = _three_forks(s)
    with pytest.raises(ValueError, match="relation"):
        s.link(a, b, "supports")
