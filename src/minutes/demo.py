"""the one-screen demo: deliberate, resolve, query the dissent, resume the
minority, and reach a second outcome.

this is the store's headline gate. the proof is not that compute was restored —
resume is re-entry, not replay — but that the preserved dissent is re-enterable
and *productive*: re-entered with the minority promoted, the council reaches a
genuinely different decision. if the second outcome matched the first, the
dissent was decorative.
"""

from __future__ import annotations

from dataclasses import dataclass

from minutes.adapter import deliberate
from minutes.llm import MockLLM, reconsider_favoring_hold, rigged_disagreement
from minutes.store import ResumePrompt, Store


@dataclass(frozen=True)
class DemoResult:
    task: str
    first_choice: str
    dissent: list[str]
    resumed: ResumePrompt
    second_choice: str

    @property
    def changed(self) -> bool:
        return self.first_choice != self.second_choice


def run_demo(store: Store | None = None) -> DemoResult:
    store = store or Store()
    llm = MockLLM(
        {
            "[round-1]": rigged_disagreement(),
            "[round-2]": reconsider_favoring_hold(),
        }
    )
    task = "deploy the release tonight?"

    first = deliberate(store, llm, f"{task} [round-1]")
    [chosen] = [f for f in store.forks(first) if f.status == "chosen"]
    dissent = store.dissent(first)
    minority = dissent[0]

    resumed = store.resume(minority.id)

    second = deliberate(store, llm, f"{task} reconsidered, minority promoted [round-2]")
    [rechosen] = [f for f in store.forks(second) if f.status == "chosen"]

    return DemoResult(
        task=task,
        first_choice=chosen.position,
        dissent=[f.position for f in dissent],
        resumed=resumed,
        second_choice=rechosen.position,
    )


def render(result: DemoResult) -> str:
    lines = [
        "minutes — deliberation demo",
        "",
        f"  task: {result.task}",
        "",
        f"  the council chose: {result.first_choice}",
        "  dissent, abandoned but preserved:",
        *[f"    - {position}" for position in result.dissent],
        "",
        "  resuming the minority report, assembled from its record alone:",
        *[f"    {line}" for line in result.resumed.text.splitlines()],
        "",
        "  the council reconsiders with the minority promoted",
        f"  second outcome: {result.second_choice}  (was: {result.first_choice})",
        "",
    ]
    if result.changed:
        lines.append("  the dissent was not decorative — re-entered, it changed the decision.")
    else:
        lines.append("  the second outcome matched the first — the dissent was decorative.")
    return "\n".join(lines)
