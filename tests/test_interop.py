"""M7: interop is isolated and the core takes zero framework dependency."""

import pathlib

import minutes
from minutes import Store, is_closed
from minutes.langgraph_interop import mirror_checkpoint

_SRC = pathlib.Path(minutes.__file__).parent
_CORE = [p for p in _SRC.glob("*.py") if p.name != "langgraph_interop.py"]


def test_no_core_module_imports_langgraph():
    # the interop module is the only place a framework name may appear.
    offenders = [p.name for p in _CORE if "langgraph" in p.read_text()]
    assert offenders == []


def test_importing_minutes_does_not_import_langgraph():
    import sys

    assert "langgraph" not in sys.modules


def test_mirror_checkpoint_lands_as_a_fork():
    s = Store()
    d = s.open("mirrored thread")
    fork_id = mirror_checkpoint(
        s, d, {"id": "1ef-abc", "thread_id": "t-7", "state": {"step": 3, "answer": 42}}
    )
    [fork] = s.forks(d)
    assert fork.id == fork_id
    assert fork.author == "langgraph"
    assert fork.context["checkpoint_id"] == "1ef-abc"
    assert fork.context["state"] == {"step": 3, "answer": 42}


def test_mirrored_fork_stays_closed():
    # a langgraph checkpoint id is not a minutes id, so it never trips the checker.
    s = Store()
    d = s.open("mirrored thread")
    mirror_checkpoint(s, d, {"id": "1ef-abc", "state": {}})
    [fork] = s.forks(d)
    assert is_closed(fork)
