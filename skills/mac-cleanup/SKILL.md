---
name: mac-cleanup
description: "Use when Cohen runs /mac-cleanup to reclaim Mac disk space, prune worktrees/caches, organize files, or verify wiring. Skip for app code refactoring or git history edits."
disable-model-invocation: true
user-invocable: true
argument-hint: "[projects|home|mac|organize|verify]"
metadata:
  short-description: "Audit, reclaim disk space, simplify files, and verify Mac health"
---

# Mac Cleanup

Audit first, get explicit approval before any delete or move, execute with zero data loss, and verify every link and LaunchAgent afterward.

## Hard guardrails

- **Never open, read, print, or move** `~/Documents/Credentials`, `.env*`, `.pem`, `.key`, `.ssh`, `.npmrc`, or shell/auth config files. If a key sits on `~/Desktop`, flag it and give Cohen the 1-line `mv` command to run himself.
- **Never empty `~/.Trash`.**
- **Never bypass hooks or sandbox limits.** If a pre-tool hook restricts recursive deletes outside `~/Projects`, run every sanctioned CLI directly (`xcrun simctl`, `colima`, `uv`, `npm`, `pnpm`, `brew`, `hdiutil`) and generate a single audited script in `~/Projects/_archive/<YYYY-MM-DD>/scripts/` for Cohen to run in Terminal.
- **Never delete `~/.grok/downloads`** (`~/.grok/bin/grok` and `agent` symlink into it).
- **Never delete mounted volumes** (`~/repos`, `/Volumes/DevCache`) without checking `mount` and detaching cleanly first.
- **Keep app-tracked paths stable:** `~/Vaults/Green`, `~/Documents/Codex`, `~/Documents/Aftersay`, and `~/Documents/Credentials`.
- **Follow** `~/Projects/_ops/CONVENTIONS.md` and `~/Documents/00-INDEX.md`.

## Phase 1 — Read-only deep audit

Run the bundled read-only audit script scoped to the requested argument (default `all`), optionally saving `--json` for a `--diff` after cleanup:

```bash
python3 "$HOME/.agents/skills/mac-cleanup/scripts/audit-mac.py" --scope "${SCOPE:-all}"
# Optional before/after snapshot:
# python3 "$HOME/.agents/skills/mac-cleanup/scripts/audit-mac.py" --scope all --json > /tmp/mac-audit-before.json
```

Scope coverage:
- `projects`: `~/Projects` disk usage, linked/orphaned worktrees (`.worktrees/`, `<repo>/.claude/worktrees/`, `~/.t3/worktrees/`), regenerable build caches (`target/`, `build/`, `build-dd/`, `build-rel/`, `.build/`, `.venv/`, `.wrangler/`, custom Xcode DerivedData dirs), and combinable/duplicate folders.
- `home`: `~/` entry count, phantom/skills-only agent dotfolders (`.kiro`, `.trae`, `.roo`, etc. — keep `.agents`, `.claude`, `.codex`, `.cursor`, `.gemini`, `.t3`, `.antigravity`), `.bak*` clutter, `~/Downloads` installers/zips, and AI transcript/cache bloat (`~/.claude/projects`, `~/.codex/sessions`, `~/.grok/sessions`, `~/.t3/{caches,scratch}`).
- `mac`: `/Volumes/DevCache` usage vs `~/.local/share/devcache.sparseimage` size (`lsof +f -- /Volumes/DevCache`), `~/Library/Developer` (always pass `-x` to `du` so it skips mounted `CoreDevice/DeviceFS`), `MobileBuildMCP`, `CoreSimulator`, `iOS DeviceSupport`, `$TMPDIR` leaked test dirs, orphaned `~/Library/pnpm/store` vs `pnpm store path`, `/opt/homebrew/share/android-commandlinetools`, APFS snapshots (`tmutil listlocalsnapshots /`), `sim-pool/pool.txt` UDID health, swap/RAM hogs, and duplicate running helpers.
- `organize`: `~/` visible entries, `~/Documents` vs `~/Documents/00-INDEX.md`, `~/Documents/Projects` vs `~/Projects` overlap, dated leftover folders (`*organized*`), empty folders, and `~/Desktop` / `~/Downloads` counts.
- `verify`: Phase 5 only (read-only verification + stale-symlink repair).

## Phase 2 — Approval gate

Present a concise findings summary (free disk space first, then top GB wins and clutter counts) and ask Cohen for explicit approval via multiple-choice questions before deleting caches, pruning worktrees, or moving user files. Never assume permission to delete unpushed work or uninstall apps.

## Phase 3 — Safe execution (zero data loss)

1. **Stale worktrees:**
   - Before removing any worktree with unpushed commits (`git log HEAD --not --remotes=origin`), export **lightweight** `git format-patch` files (only the unpushed commits, NOT multi-GB full-repo bundles) + any dirty `git diff HEAD` into `~/Projects/_archive/<YYYY-MM-DD>/worktree-patches/<name>/` and log in `~/Projects/_archive/<YYYY-MM-DD>/manifest.tsv`.
   - Remove with `git -C <main> worktree remove --force <path>` and run `git -C <main> worktree prune` on all repos.
2. **Sanctioned CLI purges:**
   - `xcrun simctl delete unavailable` (and remove older minor iOS runtimes only when approved; never touch a booted simulator). **Immediately run `~/.agents/skills/sim-pool/sim-pool doctor`** after any simulator deletion to catch stale `pool.txt` UDIDs.
   - `uv cache clean`, `npm cache clean --force`, `pnpm store prune`, `brew cleanup --prune=all -s`, `colima delete --force` (only if stopped and approved).
   - Compact `DevCache` after clearing `/Volumes/DevCache/xcode-derived/*`: `hdiutil detach /Volumes/DevCache && hdiutil compact ~/.local/share/devcache.sparseimage -batteryallowed && hdiutil attach ~/.local/share/devcache.sparseimage -nobrowse`.
3. **Outside-`~/Projects` deletes:**
   - Write one clean, commented `zsh` script to `~/Projects/_archive/<YYYY-MM-DD>/scripts/cleanup.sh` covering approved deletes (`$TMPDIR` leaked test dirs >2h old, `MobileBuildMCP`, `iOS DeviceSupport`, orphaned `~/Library/pnpm/store`, AI transcripts >N days, phantom dotfolders, `Downloads` installers, Cursor `state.vscdb` `VACUUM` when Cursor is closed).
   - Never include `~/.grok/downloads` in any delete command.
4. **Fix recurring leaks at the source:**
   - If `$TMPDIR` has hundreds/thousands of leaked test dirs, locate the `mkdtempSync` / temp-dir helper and add `after()`/`finally` cleanup, then run the test suite to prove `0` leaked dirs.
   - Keep `~/Projects/_ops/scheduled/ios-cache-sweep.sh` (weekly Sunday LaunchAgent `com.cohen.ios-cache-sweep`) up to date.

## Phase 4 — File organization & Spotlight hygiene

- Fold repo deliverables from `~/Documents/Projects/<Repo>` into `~/Projects/<Repo>/docs/deliverables/`.
- Keep `~/Documents/` to its clean top-level map (`00-INDEX.md`, `Aftersay`, `Archive`, `Career`, `Codex`, `Credentials`, `Personal`, `Projects`, `School`, `TBP`).
- Keep `~/Desktop/` and `~/Downloads/` at 0 items.
- Shield cold datasets, benchmarks, review/marketing media directories, `_releases`, and `_archive` with `.metadata_never_index`.
- Update `~/Documents/00-INDEX.md` and `~/Projects/_ops/CONVENTIONS.md` whenever structure changes.

## Phase 5 — Mandatory end-to-end verification

Run before finishing any cleanup:

1. **Audit & diff:** `python3 "$HOME/.agents/skills/mac-cleanup/scripts/audit-mac.py" --scope verify` (or `--diff /tmp/mac-audit-before.json`).
2. **LaunchAgents:** Confirm `0` missing `Program`, `ProgramArguments`, `WorkingDirectory`, or `WatchPaths` targets across `~/Library/LaunchAgents/*.plist` (if `~/.cache/ci` was cleared, restore `~/.cache/ci/kit/` so `com.cohencool.ci-nightly` stays green).
3. **Broken symlinks & CLIs:** Confirm `0` broken symlinks across `~/` (depth 1), `~/Projects` (depth 2), skill roots, `~/.grok`, and `~/.swiftpm`, and confirm `grok`, `node`, `pnpm`, `uv`, `python3`, `git`, and `brew` resolve cleanly.
4. **Sim-pool, git & sweep health:** Run `~/.agents/skills/sim-pool/sim-pool doctor`, verify `0` unexpected linked worktrees across `~/Projects`, and run `/bin/bash ~/Projects/_ops/scheduled/ios-cache-sweep.sh` (dry run) to confirm exit 0.
5. **Report:** Result first (before/after free GB, clutter counts), exact checks run, any uncommitted repo merges left for Cohen, and anything that could not be verified.
