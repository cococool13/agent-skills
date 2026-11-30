#!/usr/bin/env python3
"""Static checks for a portable upgrade skill package.

Validates frontmatter, reference and script links, and required files.
It is not an agent-behavior eval and not a model benchmark.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)
REF_RE = re.compile(r"references/([A-Za-z0-9._-]+)")
SCRIPT_RE = re.compile(r"scripts/([A-Za-z0-9._-]+)")
MAX_DESCRIPTION_CHARS = 220


def _unquote_yaml_scalar(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        quote = val[0]
        inner = val[1:-1]
        if quote == '"':
            return inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner.replace("''", "'")
    return val


def parse_frontmatter(text: str) -> dict[str, str]:
    m = FM_RE.match(text)
    if not m:
        raise ValueError("SKILL.md is missing YAML frontmatter")
    data: dict[str, str] = {}
    for raw in m.group(1).splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if ":" not in raw:
            raise ValueError(f"malformed frontmatter line: {raw}")
        key, val = raw.split(":", 1)
        data[key.strip()] = _unquote_yaml_scalar(val)
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skill-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="portable skill directory (contains SKILL.md)",
    )
    args = parser.parse_args()
    root: Path = args.skill_root.resolve()
    errors: list[str] = []

    skill = root / "SKILL.md"
    if not skill.is_file():
        print(f"ERROR: missing {skill}", file=sys.stderr)
        return 2
    text = skill.read_text(encoding="utf-8")
    lines = text.count("\n") + (0 if text.endswith("\n") else 1)
    if lines > 500:
        errors.append(f"SKILL.md has {lines} lines; keep at or under 500")

    try:
        fm = parse_frontmatter(text)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not NAME_RE.fullmatch(name):
        errors.append(f"invalid name {name!r}")
    if name != root.name:
        errors.append(f"name {name!r} does not match directory {root.name!r}")
    if not desc or len(desc) > MAX_DESCRIPTION_CHARS:
        errors.append(f"description length {len(desc)} must be 1-{MAX_DESCRIPTION_CHARS}")
    if "do not use" not in desc.lower():
        errors.append("description should include non-triggers")

    required = [
        "example-invocation.md",
        "PUBLIC-SOURCES.md",
        "scripts/validate_skill.py",
        "scripts/fingerprint_run.py",
        "scripts/parse_invocation.py",
        "scripts/check_adapters.py",
        "scripts/validate_findings.py",
        "references/00-run-contract.md",
        "references/evidence.schema.json",
    ]
    for rel in required:
        if not (root / rel).is_file():
            errors.append(f"missing required file {rel}")

    corpus_parts = [text]
    ref_dir = root / "references"
    if ref_dir.is_dir():
        for path in sorted(ref_dir.glob("*")):
            if path.is_file() and path.suffix in {".md", ".json"}:
                corpus_parts.append(path.read_text(encoding="utf-8", errors="replace"))
    corpus = "\n".join(corpus_parts)

    for rel in set(REF_RE.findall(corpus)):
        if not (root / "references" / rel).is_file():
            errors.append(f"broken reference link references/{rel}")
    for rel in set(SCRIPT_RE.findall(corpus)):
        if not (root / "scripts" / rel).is_file():
            errors.append(f"broken script link scripts/{rel}")

    schema_path = root / "references" / "evidence.schema.json"
    if schema_path.is_file():
        try:
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            if schema.get("required") != ["schemaVersion", "findings"]:
                errors.append("evidence.schema.json missing required top-level keys")
        except json.JSONDecodeError as exc:
            errors.append(f"evidence.schema.json is not valid JSON: {exc}")

    for phrase in ("coverage.md", "run-meta.json", "STALE", "report-only", "parse_invocation.py"):
        if phrase not in corpus:
            errors.append(f"expected phrase missing from package: {phrase}")

    if errors:
        print("FAIL")
        for item in errors:
            print(f"- {item}")
        return 1

    print("PASS")
    print(f"skill_root={root}")
    print(f"name={name}")
    print(f"description_chars={len(desc)}")
    print(f"skill_md_lines={lines}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
