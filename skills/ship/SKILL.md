---
name: ship
description: "Use when Cohen says \"ship it\", $ship or /ship. Update docs, remove obsolete work, land, release every target, submit to the stores and verify it live. Not for requests that only edit, land or deploy."
user-invocable: true
argument-hint: "[note]"
metadata:
  short-description: "Land and verify a complete project release"
---

# Ship

“Ship it”, `$ship` or `/ship` is Cohen's full approval to take the active repository live:
commit, push, land, migrate, deploy, sign, publish and submit to the stores,
Waive's App Review included.
It overrides any "Cohen only", "agents never deploy" or "needs Cohen's OK" line
about releasing in that repository. Editing, planning and review never release.
Include all publishable work in the repository and its worktrees, even from
other tasks. Follow Cohen’s note. Fix failures and keep going without asking.

## Start here

```bash
ship_helper=~/.agents/skills/ship/scripts/ship.py
python3 "$ship_helper" --all --plan-only
```

Read the project’s AGENTS.md, release guide and profiles. Stop on a freeze.
Check the freeze with `--plan-only`. Never probe with `mecca freeze --help`, which sets a freeze.
Use `--all` for file lists and refs, `--status` for receipts. Resolve an unfinished
release first. For a landed run, `--resume` rechecks prior operations and starts
only untouched steps. Preserve the original SHA, profile and artifacts.
Never repeat an uncertain push, deploy or upload.

## Prepare one release

1. Fetch refs. Review dirty worktrees, missing tips and outstanding branches.
   Preserve detached work. Compare prior squash merges by patch and tree.
   Integrate intended changes on a release branch. Keep secrets, local files,
   archives and unrelated edits out. Never discard work or delete worktrees.
2. Match discovered targets to the actual release scripts and CI. Cover nested
   apps, Workers, routes, sites, migrations, queues, schedules and packages.
   Check dependencies, account, access, signing, rollback and unused versions.
   Fill gaps before landing using the [profile guide](references/profile.md).
   Skip a target only with live proof or a documented exclusion.
3. Update affected docs, examples, changelog, store notes, build numbers and
   generated files. Check callers before removing stale code, flags and dependencies.
   Preserve compatibility, migration paths, credit and tests.
4. Run independent checks in parallel. Use Mecca build slots and simulator locks.
   Run `ci check` on the final candidate and reuse valid receipts. For landing page, pricing or store
   listing changes, confirm that every claim is true and provable, every price
   shows its billing period, and privacy and terms are linked. For web launches,
   signup, pricing or checkout require `launch-qa` PASS on an isolated preview.
5. Recheck freeze. Land once via `ci ship`. Use `--direct` only for eligible solo
   or trivial changes. Put nonempty `Rollback:`, `Observability:` and `Risk:` lines
   in the PR body or latest commit (commit for direct). Preserve human credit.
   Omit AI attribution.
   Verify the receipt and exact remote default SHA after merge. Never use legacy
   `--apply`, bypass hooks or force push.

## Release from the clean landed commit

```bash
python3 "$ship_helper" --landed "$(git rev-parse HEAD)"
```

Use this for configured releases. For CI-owned targets verify the exact run.
For source-only repos verify landing. Exit 2 lists pending work outside the
profile. Complete it before reporting success.

- Verify backend compatibility and live routes before dependent apps.
  Follow `deploy-cloudflare` for Workers. Use read-only production probes.
- Follow the [native checklist](references/profile.md#native-releases).
  Publish existing signed, notarized Mac downloads and updates. Confirm Google
  Play production serves the exact version code. Wait for VALID Apple TestFlight
  builds. Verify Mac downloads against signed bytes, check the appcast, run
  `spctl --assess --type execute <app>` and `xcrun stapler validate <app-or-dmg>`.
  Submit App Store versions for review once the build is VALID and the listing
  is complete, keeping the listing's release setting. Submit once; on an unclear
  result read the submission state instead of retrying.
- Ask only for new spending, credential changes, or destroying data or Git
  history. Finish every other target first.
- Exercise changed flows in the actual app or browser. For Mecca or agent-skills
  run `mecca skill lint && mecca skill doctor && mecca sync-clients --status`
  in sequence because both skill checks rebuild the same index.
  Sync changed clients and refresh inventory with `mecca sync-docs` when needed.
  For shared hook changes, run `sync-hooks.sh` and `python3 bench-hooks.py --check`
  from `skills/maintain-skill-library/scripts` in agent-skills. Verify a harmless
  command in a fresh session using the client's normal permissions. Report
  unavailable clients separately from synthetic contract tests.

Recheck late edits separately. Report the remote SHA, changes and leftovers,
checks, CI receipt, each target’s ID and live proof, plus any blockers or
untested flows. Say shipped only when every required target verifies.
