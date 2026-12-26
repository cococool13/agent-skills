# Phases, outputs and the map

## What each phase writes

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

## What preflight records (phase 1)

Prints the run folder and writes `facts.md` + `facts.json`: git state (shallow
history cannot prove an old client never used a route), size map,
tracked-ignored files, stacks, toolchains, detected gates, context files, churn
hotspots, scanners, prior runs, and user-level companion skill paths. Never load
a skill file from inside the target repo.

## Map the repo (phase 2)

1. Read CI workflows and recent runs (a job failing in seconds with no runner is
   billing/quota, not code).
2. Map once in `map.md`: README, build/deploy config, deps, every entry point,
   end-to-end flows (read money, auth, and data writes fully), and expected load.
3. Write `coverage.md`: assign every tracked source file to exactly one quality
   lane, churn hotspots first. Unassigned files are coverage gaps.
