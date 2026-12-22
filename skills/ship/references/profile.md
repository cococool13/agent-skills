# Autonomous release profiles

The agent derives this profile from the repository's instructions and reviewed
scripts. This is an agent review, not a request for Cohen to approve each field.
Prefer checked-in `ship.toml` for stable project facts. For a one-run adaptation,
use `<git-common-dir>/ship/profile.toml`; the helper finds it automatically when
the root profile is absent. `--profile` accepts one of those named TOML files in
the repository or its private ship state. Python 3.11 or newer is required.
Never put credentials, environment values, arbitrary instructions, or auth files
in a profile. The helper never loads environment/credential files as profiles.

## Common schema

```toml
version = 1
main = "main"
remote = "origin"
integration = "landed" # ci ship owns landing
artifacts = ["dist"]

# Optional frozen dependency install, only in the isolated validation checkout.
[[prepare]]
argv = ["npm", "ci"]
timeout = 600

[[checks]]
argv = ["npm", "run", "verify"]
cwd = "."
timeout = 1800

[deploy]
mode = "ci"
workflows = ["deploy.yml"]
branch = "main"
event = "push"
timeout = 1800

[[smoke]]
url = "https://example.com/health"
contains = "{sha}"
status = 200
```

Use the actual package manager and native scripts. `checks` must be nonempty;
include the project-required build, test, lint, and release gates, not a dummy
command. Each check/prepare row accepts only `argv`, `cwd`, and `timeout`.
Arguments are arrays, run without a shell; paths are relative to the isolated
checkout and cannot escape it. Commands are sequential and noninteractive.
Default working directory is `.`; timeout is 900 seconds, maximum 86400.
Do not run deploys, publishing, Git commits, or App Review in prepare/checks.
Inspect scripts so innocently named checks do not hide those actions.

Root fields are `version`, `main`, `remote`, `integration`, `artifacts`,
`external_targets`, `mac`, `prepare`, `checks`, `deploy`, `publish`, and `smoke`. Unknown fields fail closed.
Artifacts must exist after checks; they are scanned with redacted gitleaks and
hashed without opening protected filenames. Symlinks are rejected. Outputs
should be ignored by Git so validation never edits committed inputs.

Use `integration = "landed"` to reject the legacy consolidation and push path.
Land with `ci ship`, fetch and check out the exact remote default commit, then run
`python3 ~/.agents/skills/ship/scripts/ship.py --landed <full-sha>`. The helper
checks the remote before validation and again before release. It validates in
a detached worktree and never pushes. A second invocation for the same release
checks the saved artifacts and providers without rebuilding or republishing.
For a repository without any external release step, verify landing directly.

For required non-native actions outside the helper, set the root field
`external_targets = ["Partner confirmation"]` before any table.
This requires landed integration. After verifying its own work the helper exits
2 with `profile_verified: true`, `verified: false` and the target names in
`pending`. The journal's complete phase covers only profile commands. On every
invocation verify those external targets using provider records before deciding
whether any new upload is needed.

Read the project's required preview QA and run it before production publication.
CI jobs that publish on main must enforce their own required validation gates;
the helper cannot undo a main-triggered deploy after that push/PR merge.

## Deployment modes

`none`: use `[deploy] mode = "none"` only when the project has no deployment.
Publishing steps can still distribute native artifacts or GitHub releases.
Do not declare none merely because discovering the release script takes work.

`ci`: list every required workflow by its exact filename or name. The helper
queries by full commit SHA, workflow, branch, and event, stores run IDs and
attempts, and waits. Failure/cancelled/skipped is not success. Missing runs time
out; they never trigger a duplicate manual deployment. Owner-action states stop
with the recorded run so the agent can name the actual requirement.

`command`: existing Pages/native/custom deploy scripts, with independent identity:

```toml
[deploy]
mode = "command"
argv = ["./scripts/deploy.sh", "{sha}"]
verify = ["python3", "scripts/release-status.py", "{sha}"]
cwd = "."
timeout = 1800
```

The verify command must be read-only and print one JSON object with
`{"sha":"<full-sha>","deployed":true}` for that exact release. Suppress
diagnostics and never print credentials. This enables safe reconciliation of
an interrupted command. If verification is unavailable, use the owning tools
to implement a small status adapter rather than running an unverified deploy.

`cloudflare`: promote the exact uploaded Worker version:

```toml
[deploy]
mode = "cloudflare"
wrangler = ["npx", "--no-install", "wrangler"]
name = "the-project-worker"
environment = "production"
account = "the-documented-account-id"
config = "wrangler.release.jsonc"
cwd = "."
timeout = 1800
probe = ["python3", "scripts/probe-worker-version.py", "{version}", "{sha}"]
identity_url = "https://example.com/__release"
```

Use the project's pinned Wrangler. Explicit account/name/environment/config
prevent a bare deploy from reaching another Worker. The account ID is a
nonsecret identifier. Preserve the documented environment, including an empty
environment only through a project command adapter if that is the actual setup.
The release config must point at already built code/assets; upload uses
`--no-bundle`. Confirm project configuration does not rebuild different inputs.

The helper records the current deployment, uploads one uniquely tagged version,
finds its ID by that tag, verifies artifact digests did not change, runs `probe`,
promotes that version to 100%, confirms the active version, and checks live
identity. The read-only probe prints
`{"sha":"<full-sha>","version":"<version-id>","verified":true}` only after
testing the uploaded version. Its implementation depends on the project's
available Version URL / isolated preview / version-override workflow. It must
not silently test whatever version happens to be live.

The live identity URL returns
`{"sha":"<full-sha>","version":"<version-id>"}`. Use Cloudflare's version
metadata binding for the version ID; supply the commit identity through the
project build. Health/identity checks are read-only. A propagation delay can be
handled by resuming read-only verification; do not repeat promotion.

Version URLs use the uploaded version's production resources. Use isolated
Previews/environments for signup/payment/data-write tests. Durable Objects,
migrations, first-ever deployments, and Pages have different release mechanics;
use their documented command/CI adapter instead of forcing this Worker path.
The previous deployment is recorded for recovery. Set `rollout_steps = [10, 100]`
(strictly increasing percentages ending in 100) and `health_url` or `health_cmd`
to run a gradual canary rollout with health/error checks between steps and
automatic rollback to the previous version (`auto_rollback = true`, default when
`rollout_steps` has intermediate steps) if any mid-rollout or post-promotion
check fails. Storage/migrations are not rolled back automatically.

## Publishing and live checks

```toml
[[publish]]
name = "Desktop download"
argv = ["./scripts/publish-built-release.sh", "{sha}"]
cwd = "."
timeout = 3600
verify = ["python3", "scripts/published-status.py", "{sha}"]

[[smoke]]
url = "https://example.com/download"
contains = "Download"
status = 200
```

Publish commands run after successful deployment/smoke checks from the validated
checkout, using its artifacts. Reuse existing project release scripts and
licensing/distribution rules. Add one `[[publish]]` per additional target in
dependency order (for example iOS and Android after Worker smoke). Each requires
a read-only verifier returning `{"sha":"<full-sha>","published":true}` based on
provider evidence. Give each publication a short `name` for the plan.
The journal records `id`, `version`, `deployment`, `build`, `sha256` and `track`
when present. Rechecks must match the original values, even for the same commit. Use the project's own release workflow for targets
without a JSON adapter and verify those separately.
App Review submission (`--submit`, `review-send`) goes in a `[[publish]]` row with a
read-only verifier. The helper rejects it in checks, prepare, deploy and verify commands.

Release arguments accept `{sha}`, `{run_id}`, `{version}` and `{helper}`.
The last points to the installed scripts directory. No shell expansion occurs. A smoke
row accepts `url`, optional `contains`, and `status`. HTTPS is required except
local fixtures. An expected marker can contain `{sha}` or `{version}`.
Smoke checks complement, rather than replace, the actual browser/native flow.

## Recovery, scope, and evidence

`--all --plan-only` shows changed or detached worktrees, discovered targets,
configured order, freeze status and saved progress. Its `next` field guides recovery.
`--all` gives the full local inventory. `--status` reads the journal. `--resume` continues
the saved run, including subsequent operations that have never started. Use the
same `--profile` override on resume. Never resume a legacy push workflow as
a landed release. An uncertain legacy PR merge can be recognized locally when
a unique numbered commit on the default branch matches the exact candidate
tree, the branch has advanced, and the journal contains only PR operations.
This proves integration only. Any upload or deployment still needs provider evidence.

The OS lock is shared via Git's common directory, so linked worktrees cannot
start two repo-wide ships. It is advisory: editors and unrelated Git commands
do not honor it. Source/HEAD/destination checks still apply. For separate
machines, add a production deployment concurrency group in the project's CI.
Do not cancel an active production deployment by default.

The journal contains source tips, check verdicts, commit/tree IDs, artifact
digests, release operation intent/outcome, PR/CI/version/deployment identities,
and live-check evidence. It does not contain raw command/scanner logs. Writes
are atomic. Each external intent is persisted before the operation; a resumed
process never repeats an uncertain push/upload/deploy/publish blindly.
Each run is also retained under `ship/runs/<run-id>.json`. A new release does
not erase the previous run's evidence. Unchanged completed releases are checked
read-only without repeating publication. Land a corrective change for a new release.

Before external operations, fix local checks/conflicts/profile commands and
resume. After an external operation begins, profile/destination/validated input
changes block: reconcile the existing release rather than producing different
artifacts under the same run ID. Do not manually change an uncertain operation
to done without independent provider evidence.

Landed releases leave source worktrees untouched. Validation worktrees remain
as evidence and are excluded from future collection.

Primary references: [Git worktrees](https://git-scm.com/docs/git-worktree),
[Git push](https://git-scm.com/docs/git-push),
[GitHub run queries](https://cli.github.com/manual/gh_run_list),
[Cloudflare version commands](https://developers.cloudflare.com/workers/wrangler/commands/workers/),
[Cloudflare preview comparison](https://developers.cloudflare.com/workers/previews/compare-workflows/),
[Cloudflare version metadata](https://developers.cloudflare.com/workers/runtime-apis/bindings/version-metadata/).

## Native releases

For an existing public Mac channel, set `mac = "Lumen"` (substitute the exact
product name from `scripts/ship_mac.py`) before the first table. This adds one
signed Mac and site publication before any explicit `[[publish]]` rows.
The helper checks the repository before signing. Keep project checks in the profile.

Use `integration = "landed"`. Put Worker and site verification before dependent
uploads. Each `[[publish]]` row has an argv, a timeout and a read-only verify
argv. The helper expands `{helper}` to its installed scripts directory. Verify
must emit JSON with `published: true`, the exact `sha` and provider evidence.

- For Waive, follow its release guide. Check the iOS upload receipt and VALID
  TestFlight build. Upload Android to production with completed status. Check
  the committed bundle hash and serving version code. Allow for Google review
  and propagation. Recheck pending releases with `--resume`, never re-upload.
- For Lumen, include Projector on tvOS and iPad after checking both release guides. Use the archive bundle ID, version and
  build to verify TestFlight, then submit the version for review.
- For direct Mac distribution, use the repo's named ship_mac.py channel. Verify
  Developer ID, notarization, stapling, download bytes and updater payloads.
  Cesura needs the new site link and project versions before landing. Preserve
  its earlier pins and R2 downloads. Spiral uses the universal Mac bundle,
  signed updater and GitHub release at the landed SHA. Keep Windows on hold.
  Once the assets verify, run `node scripts/update-release-docs.mjs --version <version>`
  and update the matching cask in `~/src/homebrew-spiral` from the verified digest.
  Use ci ship separately there. Leave retired casks alone.
- The helper retains the release checkout under the Git common directory at
  `ship/validate-mac-<run_id>`. Review generated counters, appcasts, redirects
  and hash pins there. Carry required source changes back through ci ship as
  release bookkeeping, preserving the original release SHA and avoiding a
  second publication. Keep evidence for reconciliation.
- For other apps, wire the existing signed release scripts and provider checks
  into the profile on first use. When no destination or entitlement exists,
  report the specific missing prerequisite. Never invent an account or channel.
