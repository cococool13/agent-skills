#!/usr/bin/env python3
"""Append a structured CI/shipping papercut record to papercuts.jsonl."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

CATEGORIES = ("ci-slow", "flake", "hook", "deploy", "e2e", "tooling")
DEFAULT_LOG = Path.home() / "Projects/_ops/reports/papercuts.jsonl"


def detect_repo() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return Path(out).name if out else Path.cwd().name
    except Exception:
        return Path.cwd().name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Log a CI/tooling papercut.")
    parser.add_argument("--category", required=True, choices=CATEGORIES)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--impact", required=True)
    parser.add_argument("--cause", required=True)
    parser.add_argument("--fix", required=True)
    parser.add_argument("--repo", default=None)
    parser.add_argument(
        "--log",
        type=Path,
        default=Path(os.environ.get("PAPERCUTS_LOG", str(DEFAULT_LOG))),
    )
    args = parser.parse_args(argv)

    record = {
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "repo": args.repo or detect_repo(),
        "category": args.category,
        "summary": args.summary.strip(),
        "impact": args.impact.strip(),
        "cause": args.cause.strip(),
        "fix": args.fix.strip(),
    }
    args.log.parent.mkdir(parents=True, exist_ok=True)
    with args.log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"logged papercut to {args.log}: [{record['category']}] {record['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
