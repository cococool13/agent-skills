---
name: app-upgrade
description: "Audit or harden an existing iOS app: journeys, state machines, StoreKit, security, design, perf. Report-only by default. Do not use for Mac apps, websites, or repo-wide PR runs (repo-upgrade)."
argument-hint: "[path or area] [--report-only | --implement] [--quick | --standard | --deep]"
context: fork
compatibility: "Works from a local repo checkout with a shell and the project's own toolchain. Portable markdown for Claude Code, Codex, and similar agents. Optional companion skills are used only if already installed."
---

# App upgrade

Leave the iPhone app more correct, safer, clearer, and harder to change wrongly. For a repo-wide fix-and-PR run use `repo-upgrade`; for Mac apps `mac-app-upgrade`; for websites and Workers `website-upgrade`. This is a workflow, not a promise of zero bugs or a complete review of every file.

Read this file and `references/00-run-contract.md` first. Load phase references only when that phase starts. If this body was installed without siblings, the caller must give the absolute path to the portable `app-upgrade` folder. Do not invent missing files or companion commands.

## Setup and run contract

Run folder: `~/.app-upgrade/<repo>/run-<N>/` (or `.app-upgrade/run-<N>/` in scratch if home is not writable). Arguments: `$ARGUMENTS`.

Follow `references/00-run-contract.md` for invocation parsing, modes (report by default, implement locally on a clear fix request or exact implementation flag), depth, never-list, dirty-tree/failed-fix handling, `STALE` resume checks, and the 5-core-file + on-demand module-file evidence contract (`run-meta.json`, `map.md`, `coverage.md`, `evidence.md`, `findings.json`).

1. `python3 scripts/parse_invocation.py --out <run>/invocation.json -- $ARGUMENTS`
2. `python3 scripts/fingerprint_run.py <repo> --merge-json <run>/invocation.json --out <run>/run-meta.json`
3. `python3 scripts/check_adapters.py --out <run>/adapters.json`
4. Before reporting: `python3 scripts/validate_findings.py <run>/findings.json`

## iOS domain guardrails

- **Simulators**: Check `sim-pool` before booting, building on, or driving any iOS Simulator so no more than 2 simulators run machine-wide; prefer a `slim-sim` simulator when available or a real iPhone via Device MCP when hardware/entitlements require it.
- **Depth discipline**: `--deep` completes scoped inventory and risk rank and mutation-tests the diff if a mutator exists; model-check high-rank concurrent/retry/crash-sensitive machines only—trivial UI enums get types and tests, not TLA+.
- **Module files**: Write `threats.md`, `states.md`, `journeys.md`, `proposed-guards.md`, or `baseline.md` only when that phase ran and has findings or concrete notes; record skipped modules in `map.md`.
- **Root cause**: Name shared causes once in `evidence.md`; never use `sleep` for races or hide IDs as a "fix."

## Phases

Do applicable phases in order. Later phases use earlier artifacts.

| Phase | Load when it starts | Outcome gate |
| --- | --- | --- |
| 0. Scope and compatibility | This file + `references/00-run-contract.md` | Clients that must keep working and "done" criteria written; branch only in implement mode |
| 1. Inventory | `references/01-inventory-baseline.md` | `map.md` plus `coverage.md` with explicit gaps |
| 2. Baseline | `references/01-inventory-baseline.md` | Documented gates ran, or missing-toolchain note |
| 3. Threat model | `references/02-threat-model.md` | In-scope boundaries checked for object-level auth, webhook persist-before-ack, and secrets |
| 4. State machines | `references/03-state-and-verification.md` | Machines inventoried and ranked; high-rank invariants have a check |
| 5. Journeys | `references/04-journeys.md` | In-scope flows have written cells or `N/A` with reason |
| 6. Root cause | This file | Shared cause named once; no sleep-for-race or hidden-id "fix" |
| 7. Guards | `references/05-testing-catalog.md` | Every confirmed bug has a proposed or added guard |
| 8. Review | `references/08-review-evidence-adapters.md` | Independent review or labeled `self-review` |
| 9. Evidence pack | `references/08-review-evidence-adapters.md` | `evidence.md` lists what was not checked; `validate_findings.py` passes |

Open only when inventory shows they apply:
- Apple design, accessibility, empty/loading/error, performance: `references/06-apple-design-perf.md`
- Logs, redaction, AI-assisted work: `references/07-observability-and-ai.md`

## Optional adapters

Use only adapters present in `adapters.json` (`skill` via Skill tool, `read-file` by reading `path`, `missing` skipped and noted).

| Need | Adapter |
| --- | --- |
| Whole-repo conductor | `repo-upgrade --audit-only` (still run threat, state, journey, guard phases; no implicit PR) |
| Security lane | `security-audit` (phase 3 still owns the threat sketch) |
| Simulator pool & lighter sims | `sim-pool`, `slim-sim`, `ios-simulator-skill` |
| iOS domain specialists | `screen-time-api-engineer`, `axiom-storekit`, `axiom-accessibility`, `swift-concurrency` |
| Model-check a high-rank machine | `statechart` (`statechartCommand` from `adapters.json`; requires `statechartReady: true`) |
| Diff blast radius & review | `blast-radius`, `ponytail-review`, `tdd` |
| Adversarial / formal-gen | `interrogate`, `arena`, `create-formal-verification-skill` (only if user named them; otherwise suggest) |
