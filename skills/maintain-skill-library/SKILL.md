---
name: maintain-skill-library
description: "Audit, update, or maintain installed skills, description overlays, shared hooks, and client symlinks. Do not use for full stack audits (ai-stack-audit) or single hook edits (create-hook)."
---

# Maintain Skill Library

Keep the live skill system predictable, lean, and safe to update. Machine-specific paths, LaunchAgent schedules, and hook deployment layout live in [stack-layout.md](references/stack-layout.md).

## 1. Establish ownership

Inventory every `SKILL.md` in `~/.agents/skills`, `~/.cursor/skills`, `~/.codex/skills`, `~/.claude/skills`, enabled plugin roots, and project-local skill roots. Use `~/.agents/.skill-lock.json` to distinguish source-managed installs from original personal skills.

Classify each package as original personal, source-managed install, Codex system/curated, plugin-managed, or project-local. Keep `~/.agents/skills` as the canonical shared store and client folders (`~/.claude/skills`, `~/.cursor/skills`) as symlink views (`scripts/sync-claude-skills.py`). After upstream updates, run `scripts/prune-cursor-scan-paths.py` (read-only by default; retire extras only with explicit approval).

## 2. Audit predictability

For every package, check frontmatter, folder/name agreement, description length (140–220 chars, single-line), local context pointers, stale tool/path assumptions, body size (<= 500 lines), and trigger overlap.

For original personal skills, also verify invocation mode (`disable-model-invocation` + `agents/openai.yaml` on side-effect skills), branch boundaries, completion criteria, progressive disclosure, positive steering, and behavioral craft per [skill-authoring.md](references/skill-authoring.md): explicit decision trees, *why* on non-obvious rules, strict bounds with zero soft hedges, every line earning its place, and one focused aspect/mode per skill.

## 3. Change the smallest useful surface

- **Original personal skills**: Edit the real folder. All clients read `~/src/mecca/skills/`; where `<name>` there is a symlink, edit its target (most personal skills live in `~/src/agent-skills/skills/`), otherwise edit it in place. Verify, then run `mecca sync-clients`.
- **Source-managed installs**: Preserve upstream bodies; keep deliberate local adaptations in `instruction-edits.json` (body text) or `descriptions/` under `~/.agents/skill-overlays/`, both linked to `~/src/agent-skills/overlays/`, so updates stay conflict-checked.
- **System and plugin packages**: Report defects upstream; keep caches intact.
- **Project-local skills**: Follow the closest `AGENTS.md` and keep project knowledge local.
- **Shared guard hooks**: Canonical source is `scripts/hooks/` including the Rust multi-call crate `scripts/hooks/agent-hooks/` (`cargo build --release`, hard-linked as `guard-shell.py`, `deny-env-read.py`, `session-budget.py`, `stop-check.py`, `lint-dirty.py` in `~/.agents/hooks/` with mode `500` and `chflags uchg`). Deploy only via `scripts/sync-hooks.sh`, which builds, stages, tests, lifts/restores `chflags uchg`, and re-tests installed copies. The guards block only reading or printing secrets; deletes, deploys, merges and git commands always pass (Cohen, 2026-12-21).

Keep retirements reversible and require explicit approval before deleting or archiving files.

## 4. Verify the live tree

Run from this skill's directory after maintenance or hook changes:

- `python3 scripts/audit-context.py` — read-only discovery summary, 220-char overlay validation, global instruction links, duplicate rule bodies, and broken links (never inspects secrets or histories).
- `scripts/sync-hooks.sh --check` — build the hooks and run their full test suites without installing.
- `python3 -m unittest discover -s scripts -p 'test_*.py'` — shared hooks, context audit, instruction overrides, and maintenance safety suites.

Inspect the exact diff and smoke-test changed routing with representative positive and negative prompts. Note that disk checks prove file parity; fresh client sessions are needed to prove runtime loading.
