# minutes

a deliberation record for multi-agent reasoning.

![minutes demo — the council chooses ship, the dissent (hold) is preserved, and re-entered it changes the decision](docs/demo.png)

when a council of agents reasons through a decision, one position wins and the
rest get discarded. the losing arguments — the dissent — are exactly what you
want back later, when the winning position turns out wrong. minutes is the store
that refuses to throw dissent away.

## prior art, and the exact delta

git-for-decisions already exists; this is not that.

- **LangGraph checkpointer + time-travel** snapshots state per node, branches
  from any checkpoint, and keeps the original timeline as history. it stores
  *state blobs*, keyed by thread and checkpoint id.
- **Tree-of-Thoughts** keeps a solution tree with value scores and backtracks.
- **agent provenance / evidence-tracing** traces evidence into claims into
  actions.

none of them stores the *semantic structure of a multi-agent disagreement* —
competing positions with their justification and the dissent — as a first-class,
queryable record built for later revisitation. that gap is the delta, and it is
narrow: a schema and a query convention, not a new mechanism.

so minutes sits **beside** LangGraph, not over it: LangGraph keeps *state*,
minutes keeps *rationale*. the optional interop in `langgraph_interop.py` mirrors
checkpoints into the store; the core takes zero framework dependency and never
imports it.

the clustering kernel's idea is owed to the Analyst's `consistency.py` — that one
clusters SQL result sets, this one clusters deliberation positions, which needs a
different equivalence. credited, not imported.

## try it

```sh
pip install -e ".[dev]"
python -m minutes demo
```

the demo deliberates, resolves to one position, queries the abandoned dissent,
resumes the minority report from its record alone, and re-enters — reaching a
second, different outcome. that last step is the point: a preserved dissent that
can't change a later decision was only decorative.

```python
from minutes import Store, MockLLM, deliberate, rigged_disagreement

s = Store()
llm = MockLLM({"[x]": rigged_disagreement()})
d = deliberate(s, llm, "deploy tonight? [x]")
[fork.position for fork in s.dissent(d)]   # ['hold'] — preserved and queryable
print(s.resume(s.dissent(d)[0].id).text)   # the minority's re-entry prompt
```

## status

part one (the store) is the shippable thing: a queryable deliberation record with
preserved, re-enterable dissent. part two (the loop) is a separate bet layered on
top.

## develop

```sh
pip install -e ".[dev]"
pytest
```
