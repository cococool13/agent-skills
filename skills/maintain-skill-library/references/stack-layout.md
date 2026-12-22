# Local Stack Layout (Author Reference)

Adapt paths and schedule names to your machine. Below is how Cohen's Mac is laid out.

## Skill layers

| Layer | Location | Auto-update |
| --- | --- | --- |
| Personal skills | `cococool13/agent-skills` -> `~/.agents/skills` | manual `skills update <name>` |
| Upstream skills | emilkowalski, vercel-labs, uizze, citrolabs, etc. | unpinned; weekly job pulls latest via `npx -y skills@latest` |
| Local overlays | `~/.agents/skill-overlays/` (`descriptions/` and `instruction-edits.json` link to this repo's `overlays/`) | `post-update-patches.py` after every update |

- `~/.agents/skills` is the canonical store for shared personal and source-managed skills. Do not install duplicate real copies into client skill folders.
- Client skill directories (`~/.claude/skills`, `~/.cursor/skills`, `~/.codex/skills`, `~/.gemini/skills`, `~/.gemini/config/skills`, `~/.config/opencode/skills`, `~/.grok/skills`) are symlink views managed by `sync-claude-skills.py`. Cursor also indexes `~/.claude/skills`.
- Cursor built-ins (`~/.cursor/skills-cursor`) and live plugin caches stay untouched. Scheduled sync reports real host-specific copies instead of archiving them or exposing them to other clients.

## Weekly update job

Weekly (Monday 10:00): LaunchAgent `com.cococool.skills-update` runs `scripts/update-skills.sh` from `~/src/agent-skills/skills/maintain-skill-library/` with `npx -y skills@latest`:
1. Diff report in `~/Library/Logs/skills-update/<date>.md`
2. Update tracked lock entries in `~/.agents/.skill-lock.json`
3. Conflict-checked instruction edits (`~/.agents/skill-overlays/instruction-edits.json` via `apply-instruction-overrides.py`; e.g., strips `## Initial Response` from `emil-design-eng`)
4. Local description overlays (`post-update-patches.py`)
5. Context audit (`audit-context.py`) and scan-path report (`prune-cursor-scan-paths.py`, read-only by default; also flags broken Grok links while preserving working Grok aliases)

`update-skills.sh --dry-run` writes the report and runs checks only. An override conflict fails the update instead of overwriting changed upstream text blindly.

## Shared guard hooks (`agent-hooks` Rust binary)

- **Canonical source**: `scripts/hooks/agent-hooks/` (Rust multi-call binary crate) alongside the Python reference scripts in `scripts/hooks/`.
- **Build & deploy**: `scripts/sync-hooks.sh` runs `cargo build --release --manifest-path scripts/hooks/agent-hooks/Cargo.toml`, stages `agent-hooks` with hard-links for `guard-shell.py`, `deny-env-read.py`, `approve-once.py`, `session-budget.py`, `stop-check.py`, and `lint-dirty.py`, and runs the full test suite (`test_guard.py`, `test_shared_hooks.py`, and `--selftest` binaries) before installing to `~/.agents/hooks/`.
- **Permissions & immutability**: Installed binaries and hooks in `~/.agents/hooks/` are mode `500` and locked with `chflags uchg` (`agent-hooks`, `guard-shell.py`, `deny-env-read.py`, `approve-once.py`, `lint-dirty.py`). `sync-hooks.sh` lifts `nouchg`, replaces the files, restores `uchg`, and re-verifies the installed copies.
- **Fallback**: When `cargo` is unavailable, `sync-hooks.sh` falls back to syncing the Python reference scripts after `test_guard.py` and `--selftest` pass.
- **Grok wrapper**: `scripts/grok-wrapper.sh` loads the existing MCP environment before starting Grok and never prints credential values.
