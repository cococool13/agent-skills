#!/usr/bin/env python3
"""Validate lifecycle hook configs and hook output payloads.

Checks JSON syntax, matcher regular expressions, and catches Codex-illegal
`permissionDecision: "ask"` or legacy top-level `decision` fields.
Stdlib only. Exit 0 = PASS, 1 = FAIL, 2 = usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

VALID_CLIENTS = ("codex", "cursor", "claude", "grok")


def validate_output(doc: object, client: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["output must be a JSON object"]
    if client == "codex":
        if "decision" in doc:
            errors.append("Codex rejects legacy top-level 'decision'; use hookSpecificOutput.permissionDecision")
        hso = doc.get("hookSpecificOutput")
        if hso is not None:
            if not isinstance(hso, dict):
                errors.append("hookSpecificOutput must be an object")
            else:
                pd = hso.get("permissionDecision")
                if pd == "ask":
                    errors.append("Codex rejects permissionDecision: 'ask' (can fail open); use 'deny'")
                elif pd is not None and pd not in ("allow", "deny"):
                    errors.append(f"unsupported Codex permissionDecision: {pd!r}")
    return errors


def _check_regex(pattern: object, where: str, errors: list[str]) -> None:
    if pattern is None:
        return
    if not isinstance(pattern, str):
        errors.append(f"{where}: matcher must be a string")
        return
    try:
        re.compile(pattern)
    except re.error as exc:
        errors.append(f"{where}: invalid matcher regex {pattern!r}: {exc}")


def validate_config(doc: object, client: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["config must be a JSON object"]

    hooks = doc.get("hooks")
    if not isinstance(hooks, dict):
        return ["config must contain a 'hooks' object"]

    if client == "cursor" and doc.get("version") != 1:
        errors.append("Cursor hooks.json should set version: 1")

    for event, entries in hooks.items():
        if not isinstance(entries, list):
            errors.append(f"hooks.{event} must be an array")
            continue
        for i, entry in enumerate(entries):
            loc = f"hooks.{event}[{i}]"
            if not isinstance(entry, dict):
                errors.append(f"{loc} must be an object")
                continue
            if "matcher" in entry:
                _check_regex(entry["matcher"], loc, errors)
            if client == "cursor":
                if not isinstance(entry.get("command"), str) or not entry["command"].strip():
                    errors.append(f"{loc}: missing non-empty 'command'")
            else:
                nested = entry.get("hooks")
                if isinstance(nested, list):
                    for j, h in enumerate(nested):
                        hloc = f"{loc}.hooks[{j}]"
                        if not isinstance(h, dict):
                            errors.append(f"{hloc} must be an object")
                            continue
                        if not isinstance(h.get("command"), str) or not h["command"].strip():
                            errors.append(f"{hloc}: missing non-empty 'command'")
                        if client == "codex":
                            if h.get("permissionDecision") == "ask":
                                errors.append(f"{hloc}: Codex rejects permissionDecision: 'ask'")
                            if "decision" in h:
                                errors.append(f"{hloc}: Codex rejects legacy top-level 'decision'")
                elif not (isinstance(entry.get("command"), str) and entry["command"].strip()):
                    errors.append(f"{loc}: expected nested 'hooks' array or 'command'")

    if client == "codex":
        # Catch accidental top-level or embedded Codex-illegal output keys in config fixtures.
        if "decision" in doc:
            errors.append("Codex config/output rejects legacy top-level 'decision'")
        hso = doc.get("hookSpecificOutput")
        if isinstance(hso, dict) and hso.get("permissionDecision") == "ask":
            errors.append("Codex rejects permissionDecision: 'ask'")

    return errors


def selftest() -> int:
    failures: list[str] = []

    def expect_ok(label: str, errs: list[str]) -> None:
        if errs:
            failures.append(f"{label}: expected PASS, got {errs}")

    def expect_fail(label: str, errs: list[str], substr: str) -> None:
        if not any(substr in e for e in errs):
            failures.append(f"{label}: expected error containing {substr!r}, got {errs}")

    # 1. Valid Codex config
    expect_ok("valid codex config", validate_config({
        "hooks": {"PreToolUse": [{"matcher": "^(Bash|exec_command)$", "hooks": [{"type": "command", "command": "/abs/guard.py"}]}]}
    }, "codex"))

    # 2. Invalid matcher regex
    expect_fail("bad regex", validate_config({
        "hooks": {"PreToolUse": [{"matcher": "[unclosed", "hooks": [{"type": "command", "command": "/abs/guard.py"}]}]}
    }, "codex"), "invalid matcher regex")

    # 3. Codex-illegal permissionDecision: ask
    expect_fail("codex ask output", validate_output({
        "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "x"}
    }, "codex"), "rejects permissionDecision: 'ask'")

    # 4. Codex legacy top-level decision
    expect_fail("codex legacy decision", validate_output({
        "decision": "deny", "reason": "x"
    }, "codex"), "legacy top-level 'decision'")

    # 5. Valid Cursor config
    expect_ok("valid cursor config", validate_config({
        "version": 1,
        "hooks": {"beforeShellExecution": [{"matcher": ".*", "command": "./hooks/guard-shell.py", "timeout": 10}]}
    }, "cursor"))

    # 6. Bad JSON file handling via CLI path
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "bad.json"
        bad.write_text("{not valid json", encoding="utf-8")
        old_argv = sys.argv
        try:
            sys.argv = ["validate_hook_config.py", str(bad), "--client", "codex"]
            rc = main()
            if rc != 1:
                failures.append(f"bad json expected exit 1, got {rc}")
        finally:
            sys.argv = old_argv

    if failures:
        print("FAIL")
        for f in failures:
            print(f"- {f}")
        return 1
    print("validate_hook_config.py selftest PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", type=Path, help="path to hook config or output JSON")
    ap.add_argument("--client", choices=VALID_CLIENTS, default="codex")
    ap.add_argument("--check-output", action="store_true", help="validate a hook output JSON payload instead of a config file")
    ap.add_argument("--selftest", action="store_true", help="run built-in self-tests")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if not args.path:
        ap.error("provide a JSON file path or --selftest")
    try:
        doc = json.loads(args.path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL\n- invalid JSON or unreadable file: {exc}")
        return 1

    errors = validate_output(doc, args.client) if args.check_output else validate_config(doc, args.client)
    if errors:
        print("FAIL")
        for e in errors:
            print(f"- {e}")
        return 1
    print(f"PASS ({args.client})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
