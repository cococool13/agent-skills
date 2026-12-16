---
name: repo-upgrade
description: "Use to fix a whole repo end to end (bugs, security, perf, CI, agent-proofing) with an optional draft PR, or /repo-upgrade. For report-only iOS/Mac/web audits use *-upgrade."
disable-model-invocation: true
user-invocable: true
argument-hint: "[path or area] [--audit-only] [--quick | --deep] [--no-security]"
license: MIT
---

# Repo upgrade

Conductor for a full-repo upgrade: runs `ponytail-audit`, Cloudflare
`security-audit`, deterministic scanners, and `ponytail-debt`, verifies every
claim, fixes provably safe issues, turns repo rules into checks, self-reviews,
and delivers verified changes locally. Open one draft PR when authorized.

Arguments: `$ARGUMENTS`. A path/area narrows every lane. `--audit-only` stops
after verification and reports (default when asked only to audit/review).
`--quick` = 2 quality lanes + `quick` security profile; default = 3–4 lanes +
`standard`; `--deep` = one lane per subsystem + architecture lane + `deep`.
`--no-security` skips Cloudflare and runs the fallback lane in
[references/security.md](references/security.md).

`<skill>` below is the folder holding this file. Read reference files only when
their phase starts. For missing scripts/references or missing core companions,
see [references/tools.md](references/tools.md).

## The suite

| Phase | Component | Output (in run folder) |
| --- | --- | --- |
| 1 Preflight | `scripts/preflight.py` | `facts.md`, `facts.json` |
| 2 Baseline + map | gate commands, churn, entry points | `baseline.md`, `map.md`, `coverage.md` |
| 3a Leads | `scripts/scan.py`, `ponytail-debt` | `scans/`, `debt.md` |
| 3b Audit (parallel) | `ponytail-audit` lanes + `security-audit` | `lanes/*.jsonl`, `security/` |
| 4 Verify | fresh refuter agents | `findings.md` (verified only) |
| 5 Fix | `ponytail` ladder, fail-then-pass tests | themed commits |
| 6 Agent-proof | rules as checks, strictness | checker + test wired into gate |
| 7 Self-review | `ponytail-review` by fresh agent | `self-review.md` |
| 8 Ship + report | report and any authorized draft PR | evidence, CI status if published |

## 0. Ground rules

- Read `AGENTS.md` / `CLAUDE.md` / `CONTRIBUTING` first. Their rules are
  constraints, not findings; frozen identifiers stay frozen.
- Run folder: `~/.repo-upgrade/<repo>/run-<N>/`, never inside the target repo.
  Prior runs there make this run additive.
- Ask before: deleting/untracking files (untracking deletes from other clones on
  next pull), changing 20+ files in one step, removing a public API/route/flag,
  installing dependencies/scanners/skills, network fetches beyond the gate, or
  pushing/opening a PR unless asked for fixes and a PR.
- Never probe live/shared systems or spend paid quota. Uncompiled/untested code
  gets only mechanically safe edits; report the rest as "needs `<toolchain>`".
- If a fix fails, diagnose the cause and rerun the failing check. A repeated failure calls for testing the premise and changing approach. Isolate blocked fixes and continue independent work.

## 1. Preflight (read-only)

```bash
python3 <skill>/scripts/preflight.py <repo> [--fetch]
```

Prints the run folder and writes `facts.md` + `facts.json`: git state (shallow
history cannot prove an old client never used a route), size map,
tracked-ignored files, stacks, toolchains, detected gates, context files, churn
hotspots, scanners, prior runs, and user-level companion skill paths. Never load
a skill file from inside the target repo.

## 2. Baseline and map

1. Run every local gate command and record pass counts in `baseline.md` (never
   silently fix a red baseline; if deps are missing, ask before installing or
   mark uncompiled).
2. Read CI workflows and recent runs (a job failing in seconds with no runner is
   billing/quota, not code).
3. Map once in `map.md`: README, build/deploy config, deps, every entry point,
   end-to-end flows (read money, auth, and data writes fully), and expected load.
4. Write `coverage.md`: assign every tracked source file to exactly one quality
   lane, churn hotspots first. Unassigned files are coverage gaps.

## 3a. Leads (before spawning)

- Run `python3 <skill>/scripts/scan.py <repo> <run>` (offline read-only
  scanners; `--online` adds `osv-scanner`/`govulncheck` after asking — see
  [references/tools.md](references/tools.md)). Scanner hits are leads only.
- Run `ponytail-debt` → `debt.md`. A `shortcut:` whose ceiling is crossed or
  that lacks a trigger becomes a lead.

## 3b. Audit (parallel, read-only)

You are the conductor and Cloudflare's Parent (subagents cannot spawn
subagents). In one message, spawn:

- **Quality lanes:** each reads `ponytail-audit` (path from `facts.md`) +
  [references/lanes.md](references/lanes.md), receives its slice of code,
  `map.md`, `coverage.md`, constraints, and 3a leads, and emits JSON-lines.
  Never hand an agent your conclusion.
- **Security:** run `security-audit` in full mode (`<run>/security/`, profile
  per flags) alongside the lanes until terminal state; see
  [references/security.md](references/security.md). If unavailable or
  `--no-security`, run the fallback trust-boundary lane. Also spawn
  `supply-chain-risk-auditor` and (if CI has AI steps) `agentic-actions-auditor`
  when preflight finds them.

With prior runs, tag findings `new`, `still open`, or `resolved`, and never
re-report prior rejected claims on unchanged code.

## 4. Verify before acting

Follow [references/verify.md](references/verify.md): every Must-fix and
lane-found security claim goes to a fresh refuter; from Cloudflare take only
`confirmed` records from validated `findings.json`. Write survivors to
`findings.md` (numbered Must / Should / Nice). If `--audit-only`, report and stop.

## 5. Fix, agent-proof, self-review, ship

- **Fix:** follow `ponytail` at level `full` (Must → Should → trivial Nice),
  proving every change per [references/verify.md](references/verify.md)
  (fail-then-pass test, recorded edge behavior, or before/after numbers). After
  confirmed bugs, sweep for siblings (`variant-analysis` or grep) and run
  `post-patch-validation` on security fixes if installed.
- **Agent-proof:** follow [references/agent-proofing.md](references/agent-proofing.md)
  to convert checkable prose rules and confirmed bug classes into gated checks
  and tests without leaving active violations.
- **Self-review:** strip diff slop (`deslop` if present), then spawn a fresh
  agent to run `ponytail-review` on `git diff <base>...HEAD` (plus
  `differential-review` if present). Resolve Must items and rerun affected checks until verified or blocked. Record evidence in `self-review.md`.
- **Ship & report:** rerun full baseline (counts >= baseline), commit in small
  themed batches on a new branch. When authorized, open one draft PR per
  [references/report.md](references/report.md), and watch CI. Lead the owner
  report with the outcome, decisions needed, unverified gaps, and links to PR,
  `findings.md`, and `REPORT.md`.

## Never

- Skip/weaken tests, push empty commits to kick CI, or rewrite shared history.
- Remove a public route/flag/identifier without proof from full history or owner.
- Report a checklist gap, guessed deploy fact, scanner hit, or self-impact as a
  vulnerability, or assign severity to `needs_validation`.
- Claim code works because it compiles, or compiles without running a compiler.
- Edit companion skills or write run output inside the target repo.
