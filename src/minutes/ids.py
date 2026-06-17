"""stable, kind-namespaced ids.

every fork, deliberation, claim, and decision gets an id the moment it is made
and never changes. the matcher (M11) is an intersection over this id space, so
two rules are load-bearing from day one:

- ids are assigned once and frozen — no reuse, no reissue.
- the kind is encoded as a prefix, so a fork id and a claim id can never collide
  even though the matcher intersects across both. one id space, namespaced by
  kind, no separate collision rule needed.
"""

from __future__ import annotations

import uuid

DELIBERATION = "dlb"
FORK = "frk"
CLAIM = "clm"
REACTIVATION = "rct"


def new(kind: str) -> str:
    return f"{kind}_{uuid.uuid4().hex}"
