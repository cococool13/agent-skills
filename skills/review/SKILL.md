---
name: review
description: "Review a GitHub PR or the Monday open-PR list for a merge decision. For local diffs use ponytail-review and for whole repositories use repo-upgrade."
---

# PR review

Give Cohen a read-only merge recommendation with a PR link. Leave archived repos and Dependabot PRs alone. Use the available PR tools to inspect the entire diff against its base, checks and relevant context without cloning. Never read secrets, merge, force-push or delete a repository.

Trace changed behavior through validation, authorization, writes, errors and tests. Check for dead code, duplication, redundant dependencies and non-Cloudflare hosting. Include design findings when UI changed. Green same-repo CI alone cannot establish that a fork works without secrets.

For each material issue, give the trigger, impact and file:line. Distinguish observed results from untested risks. Hold for conflicts, missing or failing CI, material issues or live trading, basket or strategy changes. Otherwise report ready.

Only an explicit fix request authorizes edits. Use the existing checkout on the PR branch, verify the fix and use `ci ship --no-merge` when publication is authorized.
