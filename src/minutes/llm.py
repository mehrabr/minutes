"""minutes' own offline llm mock — deterministic, key-less, spend-less.

modeled on the Analyst's MockClient idea, written for minutes: credited prior
art, not an import (Decision D1). it returns scripted candidate positions chosen
by a tag in the prompt, so a test can rig a genuine disagreement — or a genuine
agreement — and get exactly that, every run.

the two canned scenarios below are load-bearing for M5's self-validation: a
rigged disagreement must land in the store as real dissent, and a rigged
agreement must produce none. if either half fails, the integration test is
validating nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Candidate:
    """one agent's position, before it becomes a fork."""

    author: str
    position: str
    justification: str
    evidence: Optional[object] = None
    context: dict = field(default_factory=dict)


class MockLLM:
    def __init__(self, scripts: dict[str, list[Candidate]]):
        self._scripts = {tag: list(cands) for tag, cands in scripts.items()}

    def respond(self, task: str) -> list[Candidate]:
        """the candidates for the one scripted tag found in the task.

        no silent default — an unscripted or ambiguous task is a test bug, not a
        thing to paper over with an empty council.
        """
        hits = [cands for tag, cands in self._scripts.items() if tag in task]
        if not hits:
            raise ValueError(f"no scripted response for: {task!r}")
        if len(hits) > 1:
            raise ValueError(f"more than one scripted tag matches: {task!r}")
        return list(hits[0])


def rigged_disagreement() -> list[Candidate]:
    """two agents agree, one dissents — the dissent is the point."""
    return [
        Candidate("scout", "ship", "tests pass and the rollback path is clean",
                  context={"turn": 1}),
        Candidate("builder", "ship", "ci is green on main",
                  context={"turn": 1}),
        Candidate("skeptic", "hold", "ci flaked twice this week and no rollback was rehearsed",
                  context={"turn": 1}),
    ]


def rigged_agreement() -> list[Candidate]:
    """everyone lands in the same place — there is nothing to dissent from."""
    return [
        Candidate("scout", "ship", "tests pass", context={"turn": 1}),
        Candidate("builder", "ship", "ci is green", context={"turn": 1}),
        Candidate("skeptic", "ship", "no blockers", context={"turn": 1}),
    ]


def reconsider_favoring_hold() -> list[Candidate]:
    """the council re-deliberates with the minority promoted, and now agrees with it.

    re-entry, not replay: a fresh sample carrying the original objection forward.
    this is what makes the resumed dissent productive rather than decorative.
    """
    return [
        Candidate("scout", "hold", "the skeptic was right — ci flaked again overnight",
                  context={"turn": 2}),
        Candidate("builder", "hold", "rollback is still unrehearsed; not worth the risk",
                  context={"turn": 2}),
        Candidate("skeptic", "hold", "same objection as before, now with fresh evidence",
                  context={"turn": 2}),
    ]
