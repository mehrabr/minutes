"""langgraph interop — isolated, optional, and the only place a framework name
appears in minutes.

the core takes zero framework dependency: nothing in the minutes package imports
this module, and importing minutes does not import langgraph. the seam is
deliberate. langgraph keeps *state* — it snapshots channel values per checkpoint
and branches the timeline; minutes keeps *rationale*. this mirrors a checkpoint's
state into a fork so a thread's branch points show up beside the deliberation
that reasoned about them, without the store learning what a checkpoint is.

the pure entry point (`mirror_checkpoint`) takes a plain dict, so it needs no
langgraph at all. `mirror_thread` reads from a real checkpoint saver and imports
langgraph lazily, here, so the core import graph stays clean.
"""

from __future__ import annotations

from minutes.store import Store


def mirror_checkpoint(
    store: Store,
    deliberation_id: str,
    checkpoint: dict,
    *,
    author: str = "langgraph",
) -> str:
    """mirror one checkpoint (a plain dict) into a fork; returns the fork id.

    the checkpoint's own id is a langgraph id, not a minutes id, so it lives in
    context as data and never collides with the minutes id space.
    """
    checkpoint_id = checkpoint["id"]
    context = {"checkpoint_id": checkpoint_id, "state": checkpoint.get("state", {})}
    if "thread_id" in checkpoint:
        context["thread_id"] = checkpoint["thread_id"]
    return store.commit(
        deliberation_id,
        author=author,
        position=f"checkpoint {checkpoint_id}",
        justification="mirrored from a langgraph checkpoint",
        evidence=None,
        context=context,
    )


def mirror_thread(
    store: Store,
    deliberation_id: str,
    checkpointer: object,
    thread_id: str,
    *,
    author: str = "langgraph",
) -> list[str]:
    """mirror every checkpoint on a thread from a real BaseCheckpointSaver."""
    from langgraph.checkpoint.base import BaseCheckpointSaver  # noqa: F401

    config = {"configurable": {"thread_id": thread_id}}
    fork_ids = []
    for tup in checkpointer.list(config):
        checkpoint = {
            "id": tup.checkpoint["id"],
            "thread_id": thread_id,
            "state": tup.checkpoint.get("channel_values", {}),
        }
        fork_ids.append(mirror_checkpoint(store, deliberation_id, checkpoint, author=author))
    return fork_ids
