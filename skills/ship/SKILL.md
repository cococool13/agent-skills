---
name: ship
description: "Use when Cohen runs /ship to consolidate, commit, merge, push, deploy, and verify the current repo autonomously. Not for read-only reviews (review) or Cloudflare-only deploys (deploy-cloudflare)."
disable-model-invocation: true
user-invocable: true
argument-hint: "[note]"
metadata:
  short-description: "Unify this repo on main and release autonomously"
---

# Ship

`/ship` and `$ship` authorize the current repository's release workflow: collect
publishable work, run `just check`, land via `.ci/bin/ship` (PR + squash-merge;
never merge by hand or push directly to `main` unless the repo has no PR flow),
deploy, publish, and verify. Existing work in this repository is included even
when another task created it. Run to completion without routine permission
questions. Editing this skill alone is not a release invocation.

Stay in the active Git repository and its registered worktrees. Do not sweep
other projects. Preserve history: no forced pushes, history rewrites, discarded
edits, branch deletion, or worktree deletion. Secrets, ignored local files,
archives and build noise stay outside commits; report leftovers honestly.
App Review submission and credential changes still require explicit separate
authorization. Project owner-only steps remain owner-only.

## Release prose

Keep every commit message, PR title/body/comment/reply, changelog, release note,
and shipping summary short, plain, and factual. State what changed and why it
matters; include `Rollback:`, `Observability:`, and `Risk:` in release PR bodies.
No praise, hype, emoji, filler, process narration, long file lists, model names,
or AI attribution. Do not add AI as author or co-author; remove AI Co-Authored-By
trailers while preserving real human credit. The helper filters supplied AI
trailers and blocks a commit if a hook adds one back.

## Discover and decide autonomously

Read the closest project `AGENTS.md` and its release/check scripts. Then run:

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
required PR workflow, use the normal PR route (squash-merge) and wait for checks.
Never disable branch protections or use `--admin`. Stop only for a genuine
unresolved conflict, missing access, owner-only requirement, or uncertain outcome.

## Run the release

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

## Pre-production QA and live verification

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

## Report

Report `main`'s full SHA, remote verification, included branches/worktrees,
checks, deployment/publish IDs and URLs, persona/live verification results, and
excluded local leftovers. Say "shipped" only when every required stage is
verified.
