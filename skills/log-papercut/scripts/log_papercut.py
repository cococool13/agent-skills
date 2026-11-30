#!/usr/bin/env python3
"""Append a structured CI/shipping papercut record to papercuts.jsonl."""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CATEGORIES = ("ci-slow", "flake", "hook", "deploy", "e2e", "tooling")
DEFAULT_LOG = Path.home() / "Projects/_ops/reports/papercuts.jsonl"
SECRET_RE = re.compile(r"(?:sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,}|AKIA[0-9A-Z]{16}|-----BEGIN\b|Bearer\s+\S+)")
DEDUPE_WINDOW = dt.timedelta(hours=24)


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


def validate_fields(fields: dict[str, str]) -> str | None:
    for key, val in fields.items():
        if not val or not val.strip():
            return f"required field --{key} must not be empty or whitespace"
        if SECRET_RE.search(val):
            return f"refusing to log secret-like value in --{key}"
    return None


def is_recent_duplicate(fh, repo: str, category: str, summary: str, now: dt.datetime) -> bool:
    fh.seek(0)
    norm_summary = summary.casefold()
    for line in fh:
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if (
            row.get("repo") == repo
            and row.get("category") == category
            and str(row.get("summary", "")).strip().casefold() == norm_summary
        ):
            ts_raw = row.get("ts")
            if isinstance(ts_raw, str):
                try:
                    ts = dt.datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=dt.timezone.utc)
                    if now - ts <= DEDUPE_WINDOW:
                        return True
                except ValueError:
                    continue
    return False


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        log_path = Path(t) / "papercuts.jsonl"
        base = ["--repo", "demo", "--log", str(log_path), "--category", "ci-slow"]

        # 1. Empty/whitespace field rejected with exit 2
        assert main([*base, "--summary", "   ", "--impact", "1m", "--cause", "x", "--fix", "y"]) == 2

        # 2. Secret-like pattern rejected with exit 2
        for bad in (
            "token sk-abcdefghijklmnop",
            "ghp_Zq7Rk2Lm9Xw4Tb8Nc1Vd",
            "AKIAIOSFODNN7EXAMPLE",
            "-----BEGIN RSA PRIVATE KEY-----",
            "Bearer eyJhbGciOiJIUzI1NiJ9",
        ):
            assert main([*base, "--summary", bad, "--impact", "1m", "--cause", "x", "--fix", "y"]) == 2, bad
        assert not log_path.exists()

        # 3. Normal append works
        assert main([*base, "--summary", "slow build", "--impact", "2m", "--cause", "cold cache", "--fix", "cache"]) == 0
        lines = log_path.read_text(encoding="utf-8").splitlines()
        assert len(lines) == 1

        # 4. 24h auto-dedupe skips duplicate
        assert main([*base, "--summary", "slow build", "--impact", "2m", "--cause", "cold cache", "--fix", "cache"]) == 0
        assert len(log_path.read_text(encoding="utf-8").splitlines()) == 1

        # 5. --force overrides dedupe
        assert main([*base, "--force", "--summary", "slow build", "--impact", "2m", "--cause", "cold cache", "--fix", "cache"]) == 0
        assert len(log_path.read_text(encoding="utf-8").splitlines()) == 2

    print("log_papercut selftest: ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Log a CI/tooling papercut.")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--category", choices=CATEGORIES)
    parser.add_argument("--summary")
    parser.add_argument("--impact")
    parser.add_argument("--cause")
    parser.add_argument("--fix")
    parser.add_argument("--repo", default=None)
    parser.add_argument("--force", action="store_true", help="Log even if a matching entry exists within 24h")
    parser.add_argument(
        "--log",
        type=Path,
        default=Path(os.environ.get("PAPERCUTS_LOG", str(DEFAULT_LOG))),
    )
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()

    missing = [k for k in ("category", "summary", "impact", "cause", "fix") if getattr(args, k) is None]
    if missing:
        print(f"error: missing required argument(s): {', '.join('--' + m for m in missing)}", file=sys.stderr)
        return 2

    fields = {
        "summary": args.summary,
        "impact": args.impact,
        "cause": args.cause,
        "fix": args.fix,
    }
    if err := validate_fields(fields):
        print(f"error: {err}", file=sys.stderr)
        return 2

    now = dt.datetime.now(dt.timezone.utc)
    repo = (args.repo or detect_repo()).strip()
    if SECRET_RE.search(repo):
        print("error: refusing to log secret-like value in --repo", file=sys.stderr)
        return 2

    record = {
        "ts": now.isoformat(timespec="seconds"),
        "repo": repo,
        "category": args.category,
        "summary": args.summary.strip(),
        "impact": args.impact.strip(),
        "cause": args.cause.strip(),
        "fix": args.fix.strip(),
    }
    args.log.parent.mkdir(parents=True, exist_ok=True)
    with args.log.open("a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            if not args.force and is_recent_duplicate(fh, repo, args.category, record["summary"], now):
                print(f"skipped duplicate papercut (logged within 24h): [{record['category']}] {record['summary']}")
                return 0
            fh.seek(0, os.SEEK_END)
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            fh.flush()
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    print(f"logged papercut to {args.log}: [{record['category']}] {record['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
