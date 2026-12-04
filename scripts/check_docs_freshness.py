#!/usr/bin/env python3
"""Fail CI when the generated agent docs are stale.

Reads `.claude/docs-generation-metadata.json`, which `/docs-generate` writes and
commits after every successful run (core ADR-001).

Exit codes:
  0  docs are fresh (or no metadata yet and --strict is not set)
  1  docs are stale, or metadata is missing under --strict, or metadata is unreadable

Usage:
  python3 scripts/check_docs_freshness.py                # last run within 30 days
  python3 scripts/check_docs_freshness.py --max-days 45
  python3 scripts/check_docs_freshness.py --strict       # missing metadata fails too

Why: generated docs only stay true if someone regenerates them. Nobody remembers to,
so the build reminds them. Dependency-free; Python 3.8+.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

METADATA = Path(".claude/docs-generation-metadata.json")


def parse_day(value, field):
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except ValueError:
        raise SystemExit(f"FAIL: {METADATA} field '{field}' is not a YYYY-MM-DD date: {value!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--max-days", type=int, default=30,
                    help="max days since the last /docs-generate run (default 30)")
    ap.add_argument("--max-full-days", type=int, default=60,
                    help="max days since the last FULL run (default 60)")
    ap.add_argument("--strict", action="store_true",
                    help="fail when no metadata file exists yet")
    ap.add_argument("--today", help=argparse.SUPPRESS)  # for tests: YYYY-MM-DD
    args = ap.parse_args()

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()

    if not METADATA.exists():
        msg = (f"{METADATA} not found: /docs-generate has never run in this repo. "
               "Run it once you have about 10 ADRs (core ADR-001).")
        if args.strict:
            print(f"FAIL: {msg}")
            return 1
        print(f"WARN: {msg}")
        return 0

    try:
        meta = json.loads(METADATA.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read {METADATA}: {exc}")
        return 1
    if not isinstance(meta, dict):
        print(f"FAIL: {METADATA} must hold a JSON object, found "
              f"{type(meta).__name__}. Ask the human to run /docs-generate to rewrite it.")
        return 1

    problems = []
    last = meta.get("last_date")
    if not last:
        problems.append("metadata has no 'last_date'")
    else:
        age = (today - parse_day(last, "last_date")).days
        print(f"Last /docs-generate run: {last} ({age} days ago, limit {args.max_days})")
        if age > args.max_days:
            problems.append(f"docs last generated {age} days ago (limit {args.max_days})")

    last_full = meta.get("last_full_date")
    if last_full:
        full_age = (today - parse_day(last_full, "last_full_date")).days
        print(f"Last FULL run: {last_full} ({full_age} days ago, limit {args.max_full_days})")
        if full_age > args.max_full_days:
            problems.append(f"last full regeneration was {full_age} days ago "
                            f"(limit {args.max_full_days})")

    if problems:
        for p in problems:
            print(f"FAIL: {p}")
        print("Fix: run /docs-generate in Claude Code and commit the result "
              "(including .claude/docs-generation-metadata.json).")
        return 1
    print("OK: generated docs are fresh.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
