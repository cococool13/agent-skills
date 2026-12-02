---
name: review
description: "Use for GitHub PR reviews or the Monday open-PR sweep: plain-English report, then stop. Not for local uncommitted diffs (ponytail-review) or full repo audits (repo-upgrade)."
---

# Review

Read-only PR review lane. Merging and deploying follow `~/.agents/AGENTS.md`.

## Review

1. Read-only via `gh pr view` / `gh pr diff` (or GitHub MCP). Never clone the repo just to review, and never read `.env*` or secret files. Review the full PR diff against its base branch, not just the last commit — commit-by-commit review misses interactions and dead code left by earlier commits (or the open-PR list for a Monday sweep).
2. Apply `ponytail-review` (`~/.agents/skills/ponytail-review/SKILL.md`) to the full PR diff: leftover, duplication, dead copy, and anything the change does not need. Flag non-Cloudflare hosting or redundant dependencies; check what the repo already uses before adding a library.
3. Check trust boundaries (validation, auth, writes, errors) and tests for what changed. Never claim verified without the command and its result.

## Report

One or two plain sentences: what changed and what you found, with the PR link. List problems as why each matters in everyday words, then `file:line`. Include design notes only if UI changed. No severity headers, no GitHub plumbing — Cohen reads PR reports to make a merge decision, not parse triage metadata.

## Finish

1. Material leftover: list it. Make fixes only when Cohen explicitly asks, using an existing local checkout on the PR's branch via `.ci/bin/ship --no-merge`.
2. Zero blockers, zero material leftovers, and green `ci/just-check`: say it is ready and stop.
3. Hold and tell Cohen in <= 3 lines: merge conflicts, a missing `ci/just-check` status, or a live trading/basket/strategy change.
4. Dependabot PRs and archived repos: leave alone; never unarchive.

## Never

- Merge, force-push, or delete a repo.
- Clone a repo for a read-only review.
- Treat same-repo green CI as proof of a no-secrets path (Dependabot or forks).
