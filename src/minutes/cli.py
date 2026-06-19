"""the query cli. the headline is `minutes demo`; the rest are thin reads over a
file-backed store so the abandoned positions are queryable from a shell.
"""

from __future__ import annotations

import argparse
from typing import Optional

from minutes.demo import render, run_demo
from minutes.store import Store


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="minutes", description="a deliberation store")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("demo", help="run the deliberate -> dissent -> resume -> second-outcome demo")

    p_dissent = sub.add_parser("dissent", help="print the abandoned positions of a deliberation")
    p_dissent.add_argument("deliberation_id")
    p_dissent.add_argument("--db", default=":memory:", help="path to a duckdb file")

    p_resume = sub.add_parser("resume", help="print a fork's re-entry prompt")
    p_resume.add_argument("fork_id")
    p_resume.add_argument("--db", default=":memory:", help="path to a duckdb file")

    args = parser.parse_args(argv)

    if args.command == "demo":
        print(render(run_demo()))
        return 0

    store = Store(args.db)
    if args.command == "dissent":
        for fork in store.dissent(args.deliberation_id):
            print(f"{fork.id}  {fork.position}")
            print(f"    {fork.justification}")
        return 0
    if args.command == "resume":
        print(store.resume(args.fork_id).text)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
