"""the quorum kernel: draw candidates, cluster by equivalence, report how
contested the result was.

generic over what a candidate is. the equivalence predicate is a Protocol
seam — the caller decides when two candidates count as the same. minutes
supplies a position-equivalence predicate so the clustering becomes the fork
structure: largest cluster is the chosen position, the rest are dissent, and
the agreement ratio is how contested the decision was.

built fresh. the Analyst's consistency.py clusters SQL result sets; this
clusters deliberation positions. credited prior art, not an import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Protocol, Sequence, TypeVar

T = TypeVar("T")


class Equivalence(Protocol[T]):
    """returns True when two candidates should land in the same cluster.

    need not be transitive — clustering is single-pass greedy, so a candidate
    joins the first cluster whose representative it matches.
    """

    def __call__(self, a: T, b: T) -> bool: ...


def cluster(candidates: Sequence[T], equivalent: Equivalence[T]) -> list[list[T]]:
    """group candidates by equivalence, preserving input order.

    each candidate joins the first existing cluster whose representative (its
    first member) it matches, otherwise it opens a new cluster. clusters and
    their members stay in first-seen order, so the result is deterministic.
    """
    clusters: list[list[T]] = []
    for candidate in candidates:
        for group in clusters:
            if equivalent(group[0], candidate):
                group.append(candidate)
                break
        else:
            clusters.append([candidate])
    return clusters


@dataclass(frozen=True)
class Verdict(Generic[T]):
    """the outcome of a judgement: the clusters, which one won, and by how much."""

    clusters: list[list[T]]
    majority_index: int
    agreement: float

    @property
    def majority(self) -> list[T]:
        return self.clusters[self.majority_index]

    @property
    def contested(self) -> bool:
        return len(self.clusters) > 1


def judge(candidates: Sequence[T], equivalent: Equivalence[T]) -> Verdict[T]:
    """cluster the candidates and report the majority and the agreement ratio.

    majority_index points at the largest cluster; ties go to the one seen
    first. agreement is the share of candidates in that cluster. raises on an
    empty input — a verdict over nothing has no majority to report.
    """
    if not candidates:
        raise ValueError("cannot judge an empty set of candidates")

    clusters = cluster(candidates, equivalent)
    majority_index = max(range(len(clusters)), key=lambda i: len(clusters[i]))
    agreement = len(clusters[majority_index]) / len(candidates)
    return Verdict(clusters=clusters, majority_index=majority_index, agreement=agreement)
