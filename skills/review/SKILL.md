---
name: review
description: >-
  Use when Cohen asks to review a branch/PR, a PR opens or pushes, or for the
  Monday leftover sweep across GitHub repos: plain-English report, then stop.
---
# Review

Cohen's builder lane, not Team Kit `review-and-ship` (use that only when he asks for the kit). If Cohen asks specifically for Bugbot or Security Review, follow `/review-bugbot` or `/review-security` once instead. Review only: merging and deploying follow `~/.agents/AGENTS.md`.

## Review
1. GitHub connector only. Never clone, never read `.env`. Full PR diff against base, not just the last commit (or the open-PR list for a sweep).
2. Apply `ponytail-review` (`~/.agents/skills/ponytail-review/SKILL.md`) to the full PR diff: leftover, duplication, dead copy, and anything the change does not need. Also flag a non-Cloudflare host or extra deps; check what the repo already uses before adding a library.
3. Check trust boundaries (validation, auth, writes, errors) and tests for what changed. Never claim verified without the command and its result.

## Report
One or two plain sentences: what changed and what you found, with the PR link. Problems: why it matters in everyday words, then `file:line`. Design notes only if UI changed. No severity headers, no GitHub plumbing.

## Finish
1. Material leftover: list it. Fix it only when Cohen asked for fixes, on the PR's branch, through `.ci/bin/ship --no-merge`.
2. Clean and mergeable: say it is ready and stop.
3. Hold and tell Cohen in ≤3 lines: merge conflicts, a missing `ci/just-check` status, or a live trading/basket/strategy change.
4. Dependabot PRs and archived repos: leave alone; never unarchive.

## Never
Merge, force-push, delete a repo. Treat same-repo green CI as proof of a no-secrets path (Dependabot/forks).
