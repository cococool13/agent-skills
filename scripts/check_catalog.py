#!/usr/bin/env python3
"""Verify repo catalog parity, link integrity, overlay hygiene, and Codex sidecars."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
OVERLAYS_DIR = ROOT / "overlays/descriptions"
README = ROOT / "README.md"
ROUTING_EVAL = ROOT / "evals/routing.json"


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    fm: dict[str, str] = {}
    for match in re.finditer(r"^([a-zA-Z0-9_-]+):\s*(.*)$", text[4:end], re.M):
        fm[match.group(1)] = match.group(2).strip().strip('"').strip("'")
    return fm


def main() -> int:
    errors: list[str] = []
    readme_text = README.read_text(encoding="utf-8")

    # 1. No stray hidden directories inside skills/ or overlays/descriptions/
    for base in (SKILLS_DIR, OVERLAYS_DIR):
        if not base.exists():
            continue
        for entry in sorted(base.iterdir()):
            if entry.is_dir() and entry.name.startswith("."):
                errors.append(f"stray hidden directory: {entry.relative_to(ROOT)}")

    own_skills: set[str] = set()
    for sdir in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")):
        own_skills.add(sdir.name)
        sm = sdir / "SKILL.md"
        if not sm.exists():
            errors.append(f"missing SKILL.md: {sdir.relative_to(ROOT)}")
            continue
        text = sm.read_text(encoding="utf-8")
        fm = parse_frontmatter(text)

        # 2. Listed in README.md
        if f"skills/{sdir.name}/SKILL.md" not in readme_text:
            errors.append(f"skill missing from README.md: {sdir.name}")

        # 3. No broken relative markdown links in SKILL.md
        for lm in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text):
            target = lm.group(1).split("#")[0].strip()
            if not target or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue
            if not (sdir / target).exists():
                errors.append(f"broken relative link in {sdir.name}/SKILL.md: {target}")

        # 4. disable-model-invocation: true must have matching Codex sidecar
        if fm.get("disable-model-invocation") == "true":
            sidecar = sdir / "agents/openai.yaml"
            if not sidecar.exists():
                errors.append(f"{sdir.name}: disable-model-invocation: true requires agents/openai.yaml")
            elif "allow_implicit_invocation: false" not in sidecar.read_text(encoding="utf-8"):
                errors.append(f"{sdir.name}: agents/openai.yaml must set allow_implicit_invocation: false")

        # 5. Single-line description, non-empty, <= 220 chars (no >- or | YAML block scalars)
        desc = fm.get("description", "")
        if not desc or desc in (">", ">-", "|", "|-"):
            errors.append(f"{sdir.name}: description must be a single-line string (found {desc!r})")
        elif len(desc) > 220:
            errors.append(f"{sdir.name}: description is {len(desc)} chars (max 220)")

    # 6. No description overlay targeting an own-repo skill
    if OVERLAYS_DIR.exists():
        for txt in sorted(OVERLAYS_DIR.glob("*.txt")):
            if txt.stem in own_skills:
                errors.append(f"own-repo skill should be edited directly, not overlaid: {txt.relative_to(ROOT)}")

    # 7. evals/routing.json covers every own-repo skill
    if ROUTING_EVAL.exists():
        routing = json.loads(ROUTING_EVAL.read_text(encoding="utf-8"))
        covered: set[str] = set()
        for case in routing.get("cases", []):
            exp = case.get("expected", "")
            if exp not in own_skills:
                errors.append(f"evals/routing.json references unknown skill: {exp}")
            covered.add(exp)
        missing_eval = sorted(own_skills - covered)
        if missing_eval:
            errors.append(f"evals/routing.json missing coverage for: {', '.join(missing_eval)}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(f"catalog check ok: {len(own_skills)} skills verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
