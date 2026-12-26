# Review a pull request

Read-only. Say whether to merge; never merge, push, comment or read secrets.

1. Read the whole diff against its base, the checks, and enough surrounding code to follow each change through validation, permission, writes, errors and tests. No clone needed: `gh pr diff <n>`, `gh pr view <n> --json title,body,files,statusCheckRollup,mergeable`.
2. Look for wrong behavior first, then missing tests, dead or duplicate code, new dependencies, hosting outside Cloudflare, and design problems if the UI changed.
3. Prove each issue: the trigger, what goes wrong, `file:line`. Mark anything you did not run as untested.

**Hold** for conflicts, failing or missing checks, a real bug, or any change to live trading, baskets or strategy. Otherwise **merge**. A fork's green checks do not show that it works with secrets.

For every open PR at once, skip archived repos and dependency bumps, and give one line each: link, merge or hold, why.

Fix only when asked: work on the PR's branch, then `ci ship --no-merge`.
