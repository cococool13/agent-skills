---
name: website-upgrade
description: "Audit or harden an existing website, web app, or Worker/API: journeys, conversion, a11y, perf, SEO, headers. Report-only by default. Do not use for iOS or Mac apps, new sites, or deploys."
argument-hint: "[path or area] [--report-only | --implement] [--quick | --standard | --deep]"
context: fork
compatibility: "Works from a local checkout with a shell and the project's own toolchain. Portable markdown for Claude Code, Codex, and similar agents. Optional companion skills are used only if already installed. Browser automation uses a host-provided adapter only."
---

# Website upgrade

Leave the site more correct, clearer, faster, safer, and easier to use. This is a workflow, not a promise of a perfect site or a complete review of every file.

Read this file and `references/00-run-contract.md` first. Load a module reference only when the routing table in `references/01-inventory-routing.md` says that module applies. If installed without siblings, the caller must provide the absolute path to `website-upgrade`.

## Setup and run contract

Run folder: `~/.website-upgrade/<repo>/run-<N>/` (or `.website-upgrade/run-<N>/` in scratch if home is not writable). Arguments: `$ARGUMENTS`.

Follow `references/00-run-contract.md` for invocation parsing, modes (report by default, implement locally on a clear fix request or exact implementation flag), depth, never-list, dirty-tree/failed-fix handling, `STALE` resume checks, and the 5-core-file + on-demand module-file evidence contract (`run-meta.json`, `map.md`, `coverage.md`, `evidence.md`, `findings.json`).

1. `python3 scripts/parse_invocation.py --out <run>/invocation.json -- $ARGUMENTS`
2. `python3 scripts/fingerprint_run.py <repo> --merge-json <run>/invocation.json --out <run>/run-meta.json`
3. `python3 scripts/check_adapters.py --out <run>/adapters.json`
4. Before reporting: `python3 scripts/validate_findings.py <run>/findings.json`

## Web domain guardrails

- **No live mutations**: Never submit real forms, send real mail/chat, charge anyone, write live CMS content, or probe production.
- **Browser automation**: Follow `agent-browsing` (Aside) or the host's built-in browser adapter. Never write a homemade shell CDP or browser-driver script.
- **Lab perf & a11y**: Run local Lighthouse first (`npx --yes lighthouse@12.8.2` against local or preview URLs only; its accessibility audit runs axe-core). Never chase a Lighthouse 100 as an end in itself.
- **Brand fidelity**: Never replace on-brand design with generic cards or stock layout slop. Never remove a public URL or redirect without compatibility evidence and user approval.
- **Root cause**: Name shared causes once in `evidence.md`; never sleep-for-race or hide an ID as a "fix."

## Phases

Do applicable phases in order. Skip N/A modules and list them in `map.md`.

| Phase | Load when it starts | Outcome gate |
| --- | --- | --- |
| 0. Scope | This file + `references/00-run-contract.md` | Clients and "done" criteria written |
| 1. Inventory & routing | `references/01-inventory-routing.md` | `map.md` names site kind(s) and modules; `coverage.md` lists gaps |
| 2. Baseline | `references/01-inventory-routing.md` | Documented gates ran, or "no documented gate" noted |
| 3. Journeys & conversion | `references/02-journeys-conversion.md` | In-scope flows have written cells or N/A reason |
| 4. A11y & responsive | `references/03-accessibility-responsive.md` | Keyboard/VoiceOver plan + viewport matrix; automated vs manual named |
| 5. Design | `references/04-design.md` | Type, spacing, copy, and states checked against existing brand |
| 6. Performance | `references/05-performance.md` | Field vs lab named; budgets, not a Lighthouse 100 target |
| 7. SEO | `references/06-seo.md` | Indexability and truthful structured data, or `noindex`/private noted |
| 8. Security | `references/07-security.md` | Headers always; app/API checks only if those surfaces exist |
| 9. Reliability & platform | `references/08-reliability-platform.md` | Only if APIs, webhooks, uploads, Workers, or a CMS exist |
| 10. Analytics & resilience | `references/09-analytics-resilience.md` | Consent/PII notes; 404/redirect/back/deep-link behavior |
| 11. States, guards, review | `references/10-states-testing-review.md` | Machines ranked; confirmed bugs have guards; review labeled; `validate_findings.py` passes |

## Optional adapters

Use only adapters present in `adapters.json` (`skill` via Skill tool, `read-file` by reading `path`, `missing` skipped and noted).

| Need | Adapter |
| --- | --- |
| Whole-repo conductor | `repo-upgrade --audit-only` (still run applicable web modules; no implicit PR) |
| Browser automation | `agent-browsing` (Aside) or host built-in browser; never shell CDP |
| Security lane | `security-audit` (module 07 still owns BOLA, webhooks, headers) |
| UI & accessibility review | `web-design-guidelines`, `impeccable` |
| Lab a11y & performance | Local Lighthouse first (`npx --yes lighthouse@12.8.2` on local/preview URLs) |
| Model-check a high-rank machine | `statechart` (`statechartCommand` from `adapters.json`; requires `statechartReady: true`) |
| Diff blast radius & review | `blast-radius`, `ponytail-review`, `tdd` |
| Adversarial, formal-gen & persona QA | `interrogate`, `arena`, `create-formal-verification-skill`, `launch-qa-five-personas`, `preship-four-personas` (recommend unless user named them) |
