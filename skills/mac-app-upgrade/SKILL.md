---
name: mac-app-upgrade
description: "Audit or harden an existing Mac app (SwiftUI, AppKit, menu bar): concurrency, persistence, TCC, signing, Sparkle. Report-only by default. Do not use for iPhone apps or notarizing."
argument-hint: "[path or area] [--report-only | --implement] [--quick | --standard | --deep]"
context: fork
compatibility: "Works from a local Mac app checkout with a shell and the project's own toolchain. Portable markdown for Claude Code, Codex, and similar agents. Optional companion skills are used only if already installed."
---

# Mac app upgrade

Leave the Mac app more correct, safer, clearer, and harder to change wrongly. This is a workflow, not a promise of a perfect app or a complete review of every file.

Read this file and `references/00-run-contract.md` first. Load a module reference only when the routing table in `references/01-inventory-routing.md` says that module applies. If installed without siblings, the caller must provide the absolute path to `mac-app-upgrade`.

## Setup and run contract

Run folder: `~/.mac-app-upgrade/<repo>/run-<N>/` (or `.mac-app-upgrade/run-<N>/` in scratch if home is not writable). Arguments: `$ARGUMENTS`.

Follow `references/00-run-contract.md` for invocation parsing, modes (report by default, implement locally on a clear fix request or exact implementation flag), depth, never-list, dirty-tree/failed-fix handling, `STALE` resume checks, and the 5-core-file + on-demand module-file evidence contract (`run-meta.json`, `map.md`, `coverage.md`, `evidence.md`, `findings.json`).

1. `python3 scripts/parse_invocation.py --out <run>/invocation.json -- $ARGUMENTS`
2. `python3 scripts/fingerprint_run.py <repo> --merge-json <run>/invocation.json --out <run>/run-meta.json`
3. `python3 scripts/check_adapters.py --out <run>/adapters.json`
4. Before reporting: `python3 scripts/validate_findings.py <run>/findings.json`

## macOS domain guardrails

- **Privacy & TCC**: Never run `tccutil reset` or wipe the user's privacy decisions.
- **Distribution & signing**: Never assume App Sandbox; infer distribution (App Store vs Developer ID) from entitlements and project config. Never submit for notarization, staple a release ticket, upload to App Store Connect, or publish an appcast unless explicitly requested—point notarization tasks to `asc-notarization`. Never invent a notarization-submit command.
- **User data & secrets**: Never read Sparkle private keys or Keychain values. Never open or mutate real `~/Library` app support, preferences, or logs as a fixture; use a temp directory.
- **GUI verification**: When verifying live macOS windows, menus, or accessibility trees, prefer `agent-browsing` (Aside / `aside-computer-use`).
- **Root cause**: Name shared causes once in `evidence.md`; never sleep-for-race or hide a permission as a "fix."

## Phases

Do applicable phases in order. Skip N/A modules and list them in `map.md`.

| Phase | Load when it starts | Outcome gate |
| --- | --- | --- |
| 0. Scope | This file + `references/00-run-contract.md` | Supported macOS versions and "done" criteria written |
| 1. Inventory & routing | `references/01-inventory-routing.md` | `map.md` names app kind(s), inferred distribution, and modules; `coverage.md` lists gaps |
| 2. Baseline | `references/01-inventory-routing.md` | Documented gates ran, or missing-toolchain note |
| 3. Lifecycle & system UI | `references/02-lifecycle-system.md` | Windows, navigation, document identity, menu-bar/sleep/display behavior |
| 4. Concurrency | `references/03-concurrency.md` | Main-actor, cancellation, and post-`await` staleness checked |
| 5. Persistence | `references/04-persistence.md` | Atomic writes, bookmarks, migrations, and recovery for existing stores |
| 6. Permissions | `references/05-permissions.md` | TCC prompts the app actually uses; never `tccutil reset` |
| 7. Accessibility | `references/06-accessibility.md` | Keyboard, VoiceOver, Dynamic Type, contrast, reduced motion |
| 8. Compat & performance | `references/07-compatibility-performance.md` | Declared OS/arch vs shipped binaries; measured comparisons if Instruments can run |
| 9. Distribution & updates | `references/08-distribution-updates.md` | Read-only signing/notarization checks; Sparkle only if an updater exists |
| 10. Network, Keychain, IPC | `references/09-security-ipc.md` | Auth, redaction, XPC, URL schemes, path hazards |
| 11. States, guards, review | `references/10-states-testing-review.md` | Machines ranked; confirmed bugs have guards; review labeled; `validate_findings.py` passes |

## Optional adapters

Use only adapters present in `adapters.json` (`skill` via Skill tool, `read-file` by reading `path`, `missing` skipped and noted).

| Need | Adapter |
| --- | --- |
| Whole-repo conductor | `repo-upgrade --audit-only` (still run applicable Mac modules; no implicit PR or ship) |
| Security lane | `security-audit` (module 10 still owns IPC, Keychain, URL schemes) |
| Native Mac GUI / AX inspection | `agent-browsing` (Aside / `aside-computer-use`) |
| Developer ID signing & notarization | `asc-notarization` (handoff only; do not submit during audit) |
| Swift & Apple specialists | `swiftui-expert-skill`, `swift-concurrency`, `swiftdata-pro`, `swift-testing-pro`, `axiom-accessibility`, `axiom-storekit` |
| Slow builds | `xcode-build-orchestrator` (report only; fixes need approval) |
| Model-check a high-rank machine | `statechart` (`statechartCommand` from `adapters.json`; requires `statechartReady: true`) |
| Diff blast radius & review | `blast-radius`, `ponytail-review`, `tdd` |
| Adversarial / formal-gen | `interrogate`, `arena`, `create-formal-verification-skill` (only if user named them; otherwise suggest `/pstack:interrogate`) |
