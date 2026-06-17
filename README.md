# minutes

a deliberation record for multi-agent reasoning.

when a council of agents reasons through a decision, one position wins and the
rest get discarded. the losing arguments — the dissent — are exactly what you
want back later, when the winning position turns out wrong. minutes is the store
that refuses to throw dissent away.

this is a schema and a query convention, not a new mechanism. it sits beside
LangGraph rather than replacing it: LangGraph keeps state, minutes keeps
rationale.

## status

early. M0 lands the foundation: the `quorum` kernel and CI.

```python
from minutes import judge

v = judge(["ship it", "ship it", "hold"], lambda a, b: a == b)
v.majority      # ['ship it', 'ship it']  -> the chosen position
v.agreement     # 0.666...                -> how contested it was
v.contested     # True                    -> dissent exists
```

the largest cluster is the position that won; the rest are dissent. the
equivalence predicate is a seam — the caller decides when two positions count as
the same.

## prior art

the kernel's clustering idea is owed to the Analyst's `consistency.py`. that one
clusters SQL result sets; this one clusters deliberation positions, which needs a
different equivalence. credited, not imported — minutes takes no code dependency
on it.

## develop

```sh
pip install -e ".[dev]"
pytest
```
