---
name: ship
description: "Use when Cohen runs /ship to check, land via ci ship, consolidate, deploy, and verify the current repo autonomously. Not for read-only reviews (review)."
disable-model-invocation: true
user-invocable: true
argument-hint: "[note]"
metadata:
  short-description: "Unify this repo on main and release autonomously"
---

# Ship

`/ship` and `$ship` authorize the current repository's release workflow: collect
publishable work, run `ci check` and land via `ci ship` (or `ci ship --direct`),
consolidate multi-branch/worktree repos and run profile-driven deploy/publish
pipelines via `ship.py` when needed, and verify the live result. Existing work
in this repository is included even when another task created it. Run to
completion without routine permission questions. Editing this skill alone is not
a release invocation.

Stay in the active Git repository (`~/src/<kebab-case>`) and its registered
worktrees. Do not sweep other projects. Preserve history: no forced pushes,
history rewrites, discarded edits, branch deletion, or worktree deletion.
Secrets, ignored local files, archives, and build noise stay outside commits;
report leftovers honestly. App Review submission and credential changes still
require explicit separate authorization. Project owner-only steps remain
owner-only. Never skip global hooks (`~/.config/ci/hooks`), disable branch
protections, or bypass gates with `--admin`.

## Preflight and Mecca controls

1. **Merge freeze check:** Check `~/.config/ci/freeze` (or `CI_FREEZE_FILE`).
   `mecca freeze` pauses autonomous merges and `mecca unfreeze` resumes them.
   When frozen, stop before merging (or use `ci ship --no-merge` to prepare a PR
   without merging) and report the freeze reason.
2. **Project context:** Read the closest project `AGENTS.md`, `ci.toml` (if
   present), and release/check scripts.
3. **Build & simulator locks:** For heavy native/Xcode builds or simulator
   checks, use `mecca slot acquire|exec` (fixed APFS build slots) and
   `ci sim-lock` / `sim-pool`.

## Release prose and self-check trailers

Keep every commit message, PR title/body/comment/reply, changelog, release note,
and shipping summary short, plain, and factual. State what changed and why it
matters. Include nonempty `Rollback:`, `Observability:`, and `Risk:` lines in
the PR body **or** the latest feature commit message (`ci ship --direct` checks
the commit message). No praise, hype, emoji, filler, process narration, long
file lists, model names, or AI attribution. Do not add AI as author or
co-author; remove AI Co-Authored-By trailers while preserving real human credit.
The helper filters supplied AI trailers and blocks a commit if a hook adds one
back.

## Land with `ci ship` (primary Mecca path)

For a clean feature branch in a Mecca-managed repo, use `ci` (installed at
`/Users/cococool/.local/bin/ci`, source in `~/src/ci`, with global hooks in
`~/.config/ci/hooks`):

```bash
ci check-fast              # sub-second pre-commit static/gitleaks checks (<3s EWMA)
ci check                   # parallel cached DAG checks + canonical commit/tree receipts
ci ship --dry-run          # preview sync, checks, risk tier, and landing action
ci ship                    # integrate default branch, check (reusing receipts), open/update PR, squash-merge
ci ship --direct           # fast-forward remote default branch directly to checked SHA (solo/trivial commits)
ci ship --no-merge         # push and open/update PR without merging
ci land-ready              # sweep open PRs in isolated checkouts under the same policy
```

- **Fast autonomous shipping (zero approval stops):** `ci check` and `ci ship`
  reuse content-addressed stage caches and canonical merge-base commit receipts,
  suppress redundant `pre-push` hook re-runs (`CI_HOOK_CHAINING=1`), and skip
  legacy `lefthook` / `.ci/bin/ci-pre-push` double-runs automatically.
- **All tiers** run project checks and PR-range `gitleaks`, and require nonempty
  `Rollback:`, `Observability:`, and `Risk:` trailers.
- **Mutation (`ci mutate`) and TLA+ (`ci tla-trace`)** run asynchronously in
  `ci nightly` (`CI_WITH_MUTATION=1`, `CI_WITH_TLA=1`) or on demand
  (`ci check --with-mutation --with-tla`), keeping `ci ship` fast (0s overhead).
- **Tier 2 diffs** (billing, auth, entitlements, release/wrangler, CI/hooks)
  run all configured stages without diff scoping plus applicable hub checks
  (`ci hub-check`) and `CI_TIER2_VERIFIER` if set — then merge automatically
  once green (no `needs-cohen` stop).
- **Direct shipping** (`ci ship --direct`) leaves the feature branch checked
  out, respects remote branch rules, and never pushes unverified commits. If
  `origin/<default>` advances during verification, rerun.
- **Receipts and freeze switch:** Confirmed landings append a receipt to
  `~/.local/state/mecca/state.db` (`actions` table, SQLite WAL) with landed SHA,
  previous default SHA, risk tier, action, and rollback command. Pause merges
  globally with `mecca freeze` / `mecca unfreeze`.

## Multi-branch consolidation and profile deploys (`ship.py`)

When consolidating multiple local branches or dirty registered worktrees across
a repo, or running `ship.toml`-driven artifact hashing, deploy/publish tracking,
and smoke verification, start with a read-only discovery pass:

```bash
python3 ~/.agents/skills/ship/scripts/ship.py --all
```

This returns the branch/worktree inventory, check candidates, and deployment
hints without mutating anything. Use `--status` to read a prior release journal.
Repo-wide mode includes all local branches, configured-remote tracking branches,
and dirty registered worktrees (detached dirty work gets a recovery branch;
internal validation worktrees are excluded).

Resolve the release plan yourself from project evidence — do not ask Cohen to
pick commands, approve a profile, approve merges, or reconfirm the authorized
release. If a profile is absent, create the smallest reviewed `ship.toml` in
this repo or `profile.toml` inside its Git `ship/` state directory; see
[references/profile.md](references/profile.md). Never guess a Cloudflare account,
Worker environment, release artifact, or destination.

Inspect every included branch tip and resolve ordinary merge conflicts using
combined intent and tests (no arbitrary ours/theirs). For protected `main` or a
required PR workflow, use the normal PR route (squash-merge with exact head-SHA
match) and wait for checks. Stop only for a genuine unresolved conflict, missing
access, owner-only requirement, or uncertain outcome.

Run the profile release:

```bash
python3 ~/.agents/skills/ship/scripts/ship.py --all --apply -m "<type>: <short summary>"
```

Use Cohen's note when provided; the helper uses `-m` for snapshots and the PR
title. It locks the repo across linked worktrees, journals the run, fetches the
remote, snapshots publishable dirty work through normal hooks and gitleaks,
merges captured branch tips into `main`, validates in an isolated detached
worktree, scans and hashes artifacts, pushes or lands via PR, tracks exact-SHA
CI/deploy/publish, fast-forwards source worktree branches, and retains all
branches, worktrees, and validation evidence.

If a shared guard requires a one-use receipt, issue it with
`~/.agents/hooks/approve-once.py --cwd <absolute-cwd> --command <exact-command>`
immediately before running that command separately in the same directory. Never
weaken shared guards or override hard denials (App Review, secrets, force push,
hook skipping, unrelated projects).

## Recover and finish

```bash
python3 ~/.agents/skills/ship/scripts/ship.py --status
python3 ~/.agents/skills/ship/scripts/ship.py --resume
```

Journal path: `<git-common-dir>/ship/latest.json`. Fix local failures and resume.
After any push/upload/deploy/publish starts, preserve the validated SHA and
artifacts; `--resume` reconciles remote/provider state read-only and never
auto-retries uncertain state-changing actions. An unchanged completed release is
verified read-only; pass `--all --apply --new-release` only for a deliberate
corrective release. If `followup_required` is true, start a fresh `--all` run to
collect late work.

## Pre-production QA, live verification, and Mecca sync

- For web launches and signup/checkout/pricing changes, run
  `launch-qa-five-personas` on an isolated preview before production promotion
  (test mode only; fix blockers until PASS). Note that Cloudflare Version URLs
  share production resources and are not isolated write-test environments.
- For customer-facing surfaces (landing, pricing, announcement, ad, launch email,
  onboarding, App Store/marketing site), also run `preship-four-personas`
  (review only; verdict must be SHIP with no blockers). Report both verdicts.
- Respect CI deploy paths; never launch a duplicate manual deploy alongside CI.
  Follow `deploy-cloudflare` for Cloudflare account/environment/rollback details.
  Native scripts may notarize or upload to TestFlight; never submit to App Review
  without Cohen's explicit yes.
- After a Mac app is notarized, run these read-only checks: `spctl --assess --verbose --type execute <app>`, `xcrun stapler validate <app-or-dmg>`, and confirm the newest appcast item has `sparkle:edSignature` and a length. Commands and context: mac-app-upgrade's `references/08-distribution-updates.md`.
- After release, exercise the changed flow in a real browser/app (HTTP 200 alone
  is not proof). Name any unavailable verification capability explicitly.
- When shipping changes to `~/src/mecca` or `~/src/agent-skills`, run the
  applicable Mecca sync checks: `mecca skill lint`, `mecca skill doctor`,
  `mecca sync-clients --status` (or `--apply` when client-facing skills,
  `AGENTS.md`, or `gateway/mcp.d/` changed), and `mecca sync-docs` when repo
  inventory changed.

## Report

Report `main`'s full SHA, remote verification, `ci ship` action/risk tier and
receipt status (`~/.local/state/mecca/state.db`), included branches/worktrees,
checks, deployment/publish IDs and URLs, persona/live verification results, and
excluded local leftovers. Say "shipped" only when every required stage is
verified.
