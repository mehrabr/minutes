"""the closed-context checker — a first-class test tool, not a one-off assert.

I2 says a fork must re-enter from its own record alone: its `context` references
no fork or deliberation id outside that record. this is the enforcement
mechanism. it scans a fork's context for anything shaped like one of our ids and
reports every id that isn't the fork's own or its deliberation's — those are the
external reads a re-entry would need, which is exactly what the invariant forbids.
"""

from __future__ import annotations

import json
import re

from minutes.store import Fork

_ID = re.compile(r"\b(?:dlb|frk|clm|rct)_[0-9a-f]{32}\b")


def referenced_ids(value: object) -> set[str]:
    """every minutes id mentioned anywhere in a json-able value."""
    return set(_ID.findall(json.dumps(value)))


def closed_context_violations(fork: Fork) -> list[str]:
    """ids the fork's context reaches for beyond its own record; empty is clean."""
    allowed = {fork.id, fork.deliberation_id}
    return sorted(referenced_ids(fork.context) - allowed)


def is_closed(fork: Fork) -> bool:
    return not closed_context_violations(fork)
