#!/usr/bin/python3
"""Stop hook: lint the files `git status --porcelain` lists in the cwd. Warn only.

Self-contained Biome/Ruff checks (batched per tool) so edits made through Bash
(sed, heredocs, scripts) get the same check as Edit/Write.
Prints {"systemMessage": ...} when there are errors; always exits 0 in hook mode.
Usage: lint-dirty.py < hook-json  |  lint-dirty.py --selftest
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

BIOME_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json", ".jsonc", ".css"}
MAX_FILES, MAX_LINES = 40, 15


def _has_config(path: Path, root: Path, names: tuple[str, ...]) -> bool:
    cur = path.parent
    while True:
        if any((cur / n).is_file() for n in names):
            return True
        if cur == root or cur.parent == cur:
            return False
        cur = cur.parent


def _find_biome(root: Path) -> str | None:
    local = root / "node_modules" / ".bin" / "biome"
    if local.is_file():
        return str(local)
    return shutil.which("biome")


def _find_ty() -> str | None:
    found = shutil.which("ty")
    if found:
        return found
    local = Path.home() / ".local" / "bin" / "ty"
    return str(local) if local.is_file() else None


def dirty_files(cwd: Path) -> tuple[Path | None, list[Path]]:
    out = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=10,
    )
    if out.returncode:
        return None, []
    root_out = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=10,
    )
    if root_out.returncode or not root_out.stdout.strip():
        return None, []
    root = Path(root_out.stdout.strip())
    files, entries = [], out.stdout.split("\0")
    i = 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        status, name = entry[:2], entry[3:]
        if status[0] in "RC":
            i += 1  # -z puts the old name next
        path = root / name
        if "D" not in status and path.is_file() and "node_modules" not in path.parts:
            files.append(path)
    return root, files[:MAX_FILES]


def lint(cwd: Path) -> list[str]:
    root, files = dirty_files(cwd)
    if not root or not files:
        return []
    errors: list[str] = []

    py_files = [
        p for p in files
        if p.suffix.lower() == ".py" and _has_config(p, root, ("ruff.toml", ".ruff.toml", "pyproject.toml"))
    ]
    ruff_bin = shutil.which("ruff") if py_files else None
    if py_files and ruff_bin:
        res = subprocess.run(
            [ruff_bin, "check", "--output-format", "concise", "--no-fix", *(str(p) for p in py_files)],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        for line in res.stdout.splitlines():
            s = line.strip()
            if s and not s.startswith(("Found ", "[*]", "help:")):
                errors.append(s)

    ty_files = [
        p for p in files
        if p.suffix.lower() == ".py" and _has_config(p, root, ("ty.toml", "pyproject.toml"))
    ]
    ty_bin = _find_ty() if ty_files else None
    if ty_files and ty_bin:
        res = subprocess.run(
            [ty_bin, "check", "--output-format", "concise", *(str(p) for p in ty_files)],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode != 0:
            for line in res.stdout.splitlines():
                s = line.strip()
                if s and not s.startswith(("Found ", "All checks passed", "help:")):
                    errors.append(s)

    biome_files = [
        p for p in files
        if p.suffix.lower() in BIOME_EXT and _has_config(p, root, ("biome.json", "biome.jsonc"))
    ]
    biome_bin = _find_biome(root) if biome_files else None
    if biome_files and biome_bin:
        res = subprocess.run(
            [biome_bin, "check", "--diagnostic-level=error", "--no-errors-on-unmatched", *(str(p) for p in biome_files)],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode != 0:
            for line in (res.stdout + "\n" + res.stderr).splitlines():
                s = line.strip()
                if s and ("error" in s.lower() or "lint/" in s or ":" in s):
                    errors.append(s)
    return errors


def main() -> None:
    data = json.load(sys.stdin)
    if data.get("stop_hook_active"):
        return
    errors = lint(Path(str(data.get("cwd") or ".")))
    if errors:
        shown = errors[:MAX_LINES] + ([f"... {len(errors) - MAX_LINES} more"] if len(errors) > MAX_LINES else [])
        print(json.dumps({"systemMessage": "Lint errors in changed files:\n" + "\n".join(shown)}))


def selftest() -> None:
    import tempfile

    if not shutil.which("ruff"):
        print("lint-dirty selftest: skipped (no ruff)")
        return
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-q", d], check=True)
        Path(d, "ruff.toml").write_text("")
        Path(d, "bad.py").write_text("import os\n")
        Path(d, "good.py").write_text("print(1)\n")
        errors = lint(Path(d))
        assert len(errors) == 1 and "bad.py" in errors[0] and "F401" in errors[0], errors
    if _find_ty():
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            Path(d, "ty.toml").write_text("")
            Path(d, "bad.py").write_text('x: int = "bad"\n')
            Path(d, "good.py").write_text("y: int = 1\n")
            errors = lint(Path(d))
            assert len(errors) == 1 and "bad.py" in errors[0] and "invalid-assignment" in errors[0], errors
    print("lint-dirty selftest: ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        try:
            main()
        except Exception:
            pass  # warn-only: never block a stop
