"""the adapter: a council's candidate positions become forks in the store.

this is the only layer that talks to an llm. it runs the quorum kernel over the
candidates, and the clustering *is* the fork structure: each distinct position
becomes one fork, the largest cluster is chosen, and the rest are abandoned —
which is to say, dissent. agreeing candidates merge into one fork rather than
each becoming a near-duplicate, so a unanimous council leaves no dissent behind.

same_position is the position-equivalence predicate minutes supplies for the
kernel's Protocol seam.
"""

from __future__ import annotations

from minutes.llm import Candidate, MockLLM
from minutes.quorum import judge
from minutes.store import Store


def same_position(a: Candidate, b: Candidate) -> bool:
    return _normalize(a.position) == _normalize(b.position)


def _normalize(position: str) -> str:
    return " ".join(position.lower().split())


def deliberate(store: Store, llm: MockLLM, task: str) -> str:
    """run a deliberation through the store and return its id, already resolved.

    one fork per distinct position; the majority position is chosen and its
    rivals abandoned, so the dissent is queryable the moment this returns.
    """
    candidates = llm.respond(task)
    verdict = judge(candidates, same_position)

    deliberation_id = store.open(task)
    fork_ids = []
    for cluster in verdict.clusters:
        representative = cluster[0]
        context = dict(representative.context)
        context["backed_by"] = [c.author for c in cluster]
        fork_ids.append(
            store.commit(
                deliberation_id,
                author=representative.author,
                position=representative.position,
                justification=representative.justification,
                evidence=representative.evidence,
                context=context,
            )
        )

    store.resolve(deliberation_id, fork_ids[verdict.majority_index])
    return deliberation_id
