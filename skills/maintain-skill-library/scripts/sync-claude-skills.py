#!/usr/bin/env python3
"""Keep every agent's view of ~/.agents/skills correct. Symlinks only; no copies.

- ~/.claude/skills and ~/.cursor/skills: one link per canonical skill, plus the
  Grok ponytail plugin skills (found by glob, so plugin hash changes self-heal).
- Host built-in copies are reported for review. Scheduled sync never archives
  a real directory or republishes host-specific copies into another client.
- This repo's own skills are reported when ~/.agents/skills holds a copy of one
  (it drifts) or lacks it, and when the checkout serving them is off main.
- ~/.local/share/node-current points at the nvm default Node, so MCP configs
  never pin a version.

Real directories and claude.ai downloads (skills/synced) are left alone.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

HOME = Path.home()
CANON = HOME / ".agents/skills"
HOST_BUILTINS = HOME / ".cursor/skills-cursor"
PONYTAIL = HOME / ".grok/installed-plugins"
# Unused plugin extras (2026-10-14 audit). Skipped in the canonical library too,
# so client views do not link them. The canonical folders stay in place.
PONYTAIL_SKIP = {"ponytail-audit", "ponytail-debt", "ponytail-gain", "ponytail-help"}
# Claude-only skips (2026-10-15 audit): built-ins cover these; asc-* are linked per App Store project.
CLAUDE_SKIP = {"code-review", "find-skills", "canvas"}
CLAUDE_SKIP_PREFIXES = ("asc-",)
# Claude-only entries from ~/.agents/skill-overlays (B4-7): ego-browser defers to the built-in browser pane.
CLAUDE_OVERRIDES = {"ego-browser": HOME / ".agents/skill-overlays/ego-browser/claude"}
VIEWS = {
    "claude": HOME / ".claude/skills",
    "cursor": HOME / ".cursor/skills",
    "gemini-config": HOME / ".gemini/config/skills",
    "gemini": HOME / ".gemini/skills",
    "codex": HOME / ".codex/skills",
    "opencode": HOME / ".config/opencode/skills",
    "grok": HOME / ".grok/skills",
}
# App-owned links stay as the app made them (the app moves the target on update).
APP_OWNED = (str(HOME / ".local/share/ego"),)
# Link targets this script may prune when the skill leaves the canonical set.
MANAGED_ROOTS = (".agents/skills", "ponytail-", "src/agent-skills/skills/", "src/stacks/skills/", "src/mecca/skills/")
# The skills folder this script lives in: the Agent Skills checkout, unless a copy is running.
OWN_SKILLS = Path(__file__).resolve().parents[2]
NVM = HOME / ".nvm"
NODE_LINK = HOME / ".local/share/node-current"


def is_host_copy(path: Path) -> bool:
    builtin = HOST_BUILTINS / path.name / "SKILL.md"
    skill = path / "SKILL.md"
    if not builtin.is_file() or not skill.is_file():
        return False
    original = builtin.read_text()
    return skill.read_text() in {original, original.replace("Cursor", "Codex")}


def host_copies() -> list[str]:
    if not HOST_BUILTINS.is_dir():
        return []
    found = []
    for builtin in sorted(HOST_BUILTINS.iterdir()):
        copy = CANON / builtin.name
        if copy.is_dir() and not copy.is_symlink() and is_host_copy(copy):
            found.append(builtin.name)
    return found


def unlinked_own_skills() -> list[str]:
    """This repo's skills that ~/.agents/skills does not link to: a copy drifts, a missing one never loads."""
    found = []
    for skill in sorted(OWN_SKILLS.iterdir()) if OWN_SKILLS.is_dir() else []:
        if not (skill / "SKILL.md").is_file():
            continue
        entry = CANON / skill.name
        if entry.is_symlink():
            if entry.resolve() == skill.resolve():
                continue
            state = "links elsewhere"
        else:
            state = "copy" if entry.exists() else "missing"
        found.append(f"{skill.name} ({state})")
    return found


def own_git(*args: str) -> str:
    """Output of a git query on this checkout; empty when git is absent or it is not a repository."""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE")}
    try:
        done = subprocess.run(["git", "-C", str(OWN_SKILLS), *args], capture_output=True, text=True, env=env)
    except OSError:
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def branch_off_main() -> str:
    """The checked-out branch when it is not main; linked skills and both launchd jobs run from it."""
    branch = own_git("symbolic-ref", "--short", "-q", "HEAD")
    return "" if branch == "main" else branch


def is_linked_worktree() -> bool:
    """A git worktree of the repo: the live links point at the main checkout, so it has nothing to report."""
    dirs = own_git("rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir").split("\n")
    return len(dirs) == 2 and dirs[0] != dirs[1]


def source_of(path: Path) -> Path:
    """Link straight to the source, not through another link (SKL-011), except app-owned links."""
    if path.is_symlink() and os.readlink(path).startswith(APP_OWNED):
        return Path(os.readlink(path))
    while path.is_symlink():  # follow links only; keep the rest of the path as written
        raw = Path(os.readlink(path))
        path = raw if raw.is_absolute() else (path.parent / raw)
        path = Path(os.path.normpath(path))
    return path


def wanted() -> dict[str, Path]:
    found: dict[str, Path] = {}
    for path in sorted(CANON.iterdir()) if CANON.is_dir() else []:
        if is_host_copy(path) or path.name in PONYTAIL_SKIP:
            continue
        if not path.name.startswith(".") and (path / "SKILL.md").is_file():
            found[path.name] = source_of(path)
    for skill_root in sorted(PONYTAIL.glob("ponytail-*/skills")):
        for path in sorted(skill_root.iterdir()):
            if path.name in PONYTAIL_SKIP:
                continue
            if path.name not in found and (path / "SKILL.md").is_file():
                found[path.name] = path
    return found


def sync_view(dest: Path, targets: dict[str, Path]) -> str:
    dest.mkdir(parents=True, exist_ok=True)
    counts = {"linked": 0, "kept": 0, "skipped-real": 0, "removed": 0}
    for name, target in targets.items():
        link = dest / name
        if link.is_symlink():
            if Path(os.readlink(link)) == target:
                counts["kept"] += 1
                continue
            link.unlink()
        elif link.exists():
            counts["skipped-real"] += 1
            continue
        link.symlink_to(target)
        counts["linked"] += 1
    for link in sorted(dest.iterdir()):
        if link.name in targets or link.name == "synced" or not link.is_symlink():
            continue
        raw = os.readlink(link)
        if any(root in raw for root in MANAGED_ROOTS) or not link.exists():
            link.unlink()
            counts["removed"] += 1
    return ", ".join(f"{v} {k}" for k, v in counts.items())


def sync_node_link() -> str:
    alias = NVM / "alias/default"
    versions = NVM / "versions/node"
    if not versions.is_dir():
        return "node-current: no nvm"
    wanted_version = alias.read_text().strip().lstrip("v") if alias.is_file() else ""
    matches = sorted(
        (p for p in versions.iterdir()
         if p.is_dir() and (p.name.lstrip("v") == wanted_version
                            or p.name.lstrip("v").startswith(wanted_version + "."))),
        key=lambda p: [int(x) if x.isdigit() else 0 for x in p.name.lstrip("v").split(".")],
    )
    if not matches:
        return f"node-current: no install matches alias {wanted_version!r}"
    target = matches[-1]
    if NODE_LINK.is_symlink() and NODE_LINK.resolve() == target.resolve():
        return f"node-current: {target.name}"
    NODE_LINK.parent.mkdir(parents=True, exist_ok=True)
    if NODE_LINK.is_symlink():
        NODE_LINK.unlink()
    NODE_LINK.symlink_to(target)
    return f"node-current: now {target.name}"


def main() -> int:
    copies = host_copies()
    if copies:
        print(f"host-specific copies retained for review: {', '.join(copies)}")
    if OWN_SKILLS.resolve() == CANON.resolve():
        print("running from a copy in ~/.agents/skills, not the Agent Skills checkout")
    elif not is_linked_worktree():
        unlinked = unlinked_own_skills()
        if unlinked:
            print(f"own skills not linked from ~/.agents/skills: {', '.join(unlinked)}")
        branch = branch_off_main()
        if branch:
            print(f"Agent Skills checkout is on {branch}, not main: linked skills are served from that branch")
    targets = wanted()
    for host, dest in VIEWS.items():
        view = targets if host != "claude" else {
            n: p for n, p in targets.items()
            if n not in CLAUDE_SKIP and not n.startswith(CLAUDE_SKIP_PREFIXES)}
        if host == "claude":
            view.update({n: p for n, p in CLAUDE_OVERRIDES.items() if (p / "SKILL.md").is_file()})
        print(f"{host} skills: {sync_view(dest, view)}")
    print(sync_node_link())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
