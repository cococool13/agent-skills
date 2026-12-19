#!/usr/bin/env python3
"""Read-only Cloudflare pre-deploy check: inspects wrangler config, .assetsignore, and git status."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import tomllib
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]


def strip_jsonc(text: str) -> str:
    """Strip // and /* */ comments and trailing commas from JSONC."""
    out: list[str] = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
        elif ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    cleaned = "".join(out)
    return re.sub(r",(\s*[}\]])", r"\1", cleaned)


def load_wrangler(repo: Path) -> tuple[Path | None, dict, str | None]:
    for name in ("wrangler.jsonc", "wrangler.json", "wrangler.toml"):
        path = repo / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if name.endswith(".toml"):
            if tomllib is not None:
                try:
                    return path, tomllib.loads(text), None
                except ValueError as exc:
                    return path, {}, f"malformed {name}: {exc}"
            return path, {}, None
        try:
            data = json.loads(strip_jsonc(text))
            if not isinstance(data, dict):
                return path, {}, f"malformed {name}: top-level JSON must be an object"
            return path, data, None
        except ValueError as exc:
            return path, {}, f"malformed {name}: {exc}"
    return None, {}, None


def check_repo(repo: Path) -> dict:
    repo = repo.resolve()
    cfg_path, cfg, cfg_err = load_wrangler(repo)
    warnings: list[str] = []
    mode = "unknown"
    assets_dir: str | None = None
    envs: list[str] = []

    if cfg_path is None:
        warnings.append("no wrangler.jsonc, wrangler.json, or wrangler.toml found")
    elif cfg_err is not None:
        warnings.append(cfg_err)
    else:
        if "pages_build_output_dir" in cfg:
            mode = "pages"
        else:
            assets = cfg.get("assets")
            if isinstance(assets, dict) and assets.get("directory"):
                mode = "workers-static-assets"
                assets_dir = str(assets["directory"])
            elif cfg.get("main") or cfg.get("name"):
                mode = "workers"
        env_obj = cfg.get("env")
        if isinstance(env_obj, dict):
            envs = sorted(str(k) for k in env_obj.keys())

    assetsignore_info: dict | None = None
    if assets_dir:
        candidate = repo / assets_dir / ".assetsignore"
        found = candidate if candidate.is_file() else None
        if found is None:
            assetsignore_info = {"checked": True, "found": None, "missing_patterns": [".env*", "_archive", "*.md"]}
            warnings.append(f"Workers assets.directory ({assets_dir}) configured without .assetsignore")
        else:
            lines = {l.strip() for l in found.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip() and not l.strip().startswith("#")}
            missing = [p for p in (".env*", "_archive", "*.md") if not any(p.rstrip("/*") in l for l in lines)]
            assetsignore_info = {"checked": True, "found": str(found.relative_to(repo)), "missing_patterns": missing}
            if missing:
                warnings.append(f".assetsignore missing recommended patterns: {', '.join(missing)}")

    git_clean: bool | None = None
    dirty_count = 0
    try:
        res = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, timeout=30)
        if res.returncode == 0:
            dirty_lines = [l for l in res.stdout.splitlines() if l.strip()]
            dirty_count = len(dirty_lines)
            git_clean = dirty_count == 0
            if not git_clean:
                warnings.append(f"working tree has {dirty_count} uncommitted change(s)")
    except (OSError, subprocess.TimeoutExpired):
        pass

    return {
        "repo": str(repo),
        "wrangler_config": str(cfg_path.relative_to(repo)) if cfg_path else None,
        "name": cfg.get("name"),
        "mode": mode,
        "environments": envs,
        "assets_directory": assets_dir,
        "assetsignore": assetsignore_info,
        "git_clean": git_clean,
        "dirty_count": dirty_count,
        "warnings": warnings,
        "ok": cfg_path is not None and cfg_err is None and (git_clean is not False) and not (assetsignore_info and assetsignore_info["found"] is None),
    }


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)

        # 1. Pages repo: clean, no .assetsignore warning
        pages = root / "pages-site"
        pages.mkdir()
        (pages / "wrangler.jsonc").write_text('// comment\n{"name": "demo-pages", "pages_build_output_dir": "dist",}\n')
        for cmd in (["init", "-q", "-b", "main"], ["add", "-A"],
                    ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "init"]):
            subprocess.run(["git", "-C", str(pages), *cmd], check=True, capture_output=True)
        r1 = check_repo(pages)
        assert r1["mode"] == "pages", r1
        assert r1["assetsignore"] is None, r1
        assert r1["git_clean"] is True and r1["ok"] is True, r1

        # 2. Workers static assets with named envs, missing .assetsignore, dirty tree
        worker = root / "worker-site"
        (worker / "public").mkdir(parents=True)
        (worker / "wrangler.toml").write_text(
            'name = "demo-worker"\n[assets]\ndirectory = "public"\n[env.staging]\nname = "demo-staging"\n[env.production]\nname = "demo-prod"\n'
        )
        subprocess.run(["git", "-C", str(worker), "init", "-q", "-b", "main"], check=True, capture_output=True)
        r2 = check_repo(worker)
        assert r2["mode"] == "workers-static-assets", r2
        assert r2["environments"] == ["production", "staging"], r2
        assert r2["assetsignore"] and r2["assetsignore"]["found"] is None, r2
        assert r2["git_clean"] is False and r2["ok"] is False, r2

        # 3. Adding .assetsignore + committing makes worker ok
        (worker / "public" / ".assetsignore").write_text(".env*\n_archive/\n*.md\n")
        for cmd in (["add", "-A"],
                    ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "init"]):
            subprocess.run(["git", "-C", str(worker), *cmd], check=True, capture_output=True)
        r3 = check_repo(worker)
        assert r3["ok"] is True and r3["warnings"] == [], r3

    print("predeploy_check selftest: ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    result = check_repo(Path(args.repo))
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
