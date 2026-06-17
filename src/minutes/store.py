"""the store: deliberations, forks, and the edges between them, over DuckDB.

DuckDB's FK and constraint support is partial — it will not reliably reject a
dangling self-referential edge or a cycle — so referential and DAG integrity
are enforced here, in the store layer, and proven by the invariant tests. The
schema's REFERENCES would be documentation at best, so it is left off; nothing
here trusts the engine to catch a bad row.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import duckdb

from minutes import ids

RELATIONS = ("refines", "rebuts", "forks")
FORK_STATUSES = ("live", "chosen", "abandoned")


@dataclass(frozen=True)
class Fork:
    id: str
    deliberation_id: str
    author: str
    position: str
    justification: str
    evidence: Optional[object]
    context: object
    status: str
    created_at: datetime


@dataclass(frozen=True)
class Edge:
    deliberation_id: str
    parent_id: str
    child_id: str
    relation: str


@dataclass(frozen=True)
class DAG:
    nodes: list[Fork]
    edges: list[Edge]


_SCHEMA = """
CREATE TABLE deliberation (
  id          TEXT PRIMARY KEY,
  task        TEXT NOT NULL,
  status      TEXT NOT NULL DEFAULT 'open',
  created_at  TIMESTAMP DEFAULT now()
);

CREATE TABLE fork (
  id              TEXT PRIMARY KEY,
  deliberation_id TEXT NOT NULL,
  author          TEXT NOT NULL,
  position        TEXT NOT NULL,
  justification   TEXT NOT NULL,
  evidence        JSON,
  context         JSON NOT NULL,
  status          TEXT NOT NULL DEFAULT 'live',
  created_at      TIMESTAMP DEFAULT now()
);

CREATE TABLE edge (
  deliberation_id TEXT NOT NULL,
  parent_id       TEXT NOT NULL,
  child_id        TEXT NOT NULL,
  relation        TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path: str = ":memory:"):
        self.con = duckdb.connect(path)
        self._migrate()

    def _migrate(self) -> None:
        existing = self.con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_name = 'deliberation'"
        ).fetchone()
        if not existing:
            self.con.execute(_SCHEMA)

    # --- M1: open / commit / forks ---

    def open(self, task: str) -> str:
        deliberation_id = ids.new(ids.DELIBERATION)
        self.con.execute(
            "INSERT INTO deliberation (id, task) VALUES (?, ?)",
            [deliberation_id, task],
        )
        return deliberation_id

    def commit(
        self,
        deliberation_id: str,
        author: str,
        position: str,
        justification: str,
        evidence: object = None,
        context: Optional[object] = None,
    ) -> str:
        if context is None:
            raise ValueError("context is required — a fork must carry what it needs to re-enter")
        if not self._deliberation_exists(deliberation_id):
            raise ValueError(f"no such deliberation: {deliberation_id}")

        fork_id = ids.new(ids.FORK)
        self.con.execute(
            """
            INSERT INTO fork
              (id, deliberation_id, author, position, justification, evidence, context, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'live')
            """,
            [
                fork_id,
                deliberation_id,
                author,
                position,
                justification,
                None if evidence is None else json.dumps(evidence),
                json.dumps(context),
            ],
        )
        return fork_id

    def forks(self, deliberation_id: str, status: Optional[str] = None) -> list[Fork]:
        sql = (
            "SELECT id, deliberation_id, author, position, justification, evidence, "
            "context, status, created_at FROM fork WHERE deliberation_id = ?"
        )
        params: list[object] = [deliberation_id]
        if status is not None:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY created_at, id"
        return [self._row_to_fork(row) for row in self.con.execute(sql, params).fetchall()]

    # --- M2: link / log ---

    def link(self, parent_id: str, child_id: str, relation: str) -> None:
        if relation not in RELATIONS:
            raise ValueError(f"unknown relation: {relation}")
        if parent_id == child_id:
            raise ValueError("an edge cannot point a fork at itself")

        parent = self._fork_deliberation(parent_id)
        child = self._fork_deliberation(child_id)
        if parent is None or child is None:
            missing = parent_id if parent is None else child_id
            raise ValueError(f"dangling edge — no such fork: {missing}")
        if parent != child:
            raise ValueError("an edge must stay within one deliberation")

        if self._reachable(child_id, parent_id, parent):
            raise ValueError("edge would create a cycle")

        self.con.execute(
            "INSERT INTO edge (deliberation_id, parent_id, child_id, relation) VALUES (?, ?, ?, ?)",
            [parent, parent_id, child_id, relation],
        )

    def log(self, deliberation_id: str) -> DAG:
        return DAG(nodes=self.forks(deliberation_id), edges=self._edges(deliberation_id))

    # --- internals ---

    def _deliberation_exists(self, deliberation_id: str) -> bool:
        return (
            self.con.execute(
                "SELECT 1 FROM deliberation WHERE id = ?", [deliberation_id]
            ).fetchone()
            is not None
        )

    def _fork_deliberation(self, fork_id: str) -> Optional[str]:
        row = self.con.execute(
            "SELECT deliberation_id FROM fork WHERE id = ?", [fork_id]
        ).fetchone()
        return row[0] if row else None

    def _edges(self, deliberation_id: str) -> list[Edge]:
        rows = self.con.execute(
            "SELECT deliberation_id, parent_id, child_id, relation FROM edge "
            "WHERE deliberation_id = ? ORDER BY parent_id, child_id",
            [deliberation_id],
        ).fetchall()
        return [Edge(*row) for row in rows]

    def _reachable(self, src: str, dst: str, deliberation_id: str) -> bool:
        """True if dst is reachable from src following parent->child edges."""
        if src == dst:
            return True
        adjacency: dict[str, list[str]] = {}
        for edge in self._edges(deliberation_id):
            adjacency.setdefault(edge.parent_id, []).append(edge.child_id)
        seen: set[str] = set()
        stack = [src]
        while stack:
            node = stack.pop()
            if node == dst:
                return True
            if node in seen:
                continue
            seen.add(node)
            stack.extend(adjacency.get(node, []))
        return False

    def _row_to_fork(self, row: tuple) -> Fork:
        evidence = json.loads(row[5]) if row[5] is not None else None
        context = json.loads(row[6]) if row[6] is not None else None
        return Fork(
            id=row[0],
            deliberation_id=row[1],
            author=row[2],
            position=row[3],
            justification=row[4],
            evidence=evidence,
            context=context,
            status=row[7],
            created_at=row[8],
        )
