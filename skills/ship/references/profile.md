# ship.toml

One file at the repo root says how this project is released. Unknown fields fail.

```toml
version = 1
main = "main"
remote = "origin"
mac = "Lumen"                        # optional: a Mac channel in scripts/ship_mac.py
artifacts = ["dist"]                 # optional: built files to scan and pin
external_targets = ["Partner page"]  # optional: released by hand; ship exits 2 to remind you

[[prepare]]                          # optional: install dependencies
argv = ["npm", "ci"]

[[checks]]                           # required
argv = ["ci", "check"]
timeout = 3600

[deploy]                             # optional: runs first
mode = "command"
name = "Worker + site"
argv = ["./scripts/deploy.sh", "{sha}"]
verify = ["node", "scripts/release-status.mjs", "{sha}"]
timeout = 900

[[smoke]]                            # optional: after deploy
url = "https://example.com/health"
contains = "{sha}"

[[publish]]                          # optional: after smoke; one failing does not stop the next
name = "iOS TestFlight"
argv = ["python3", "scripts/release.py", "upload", "{sha}"]
verify = ["python3", "scripts/release.py", "status", "{sha}"]
timeout = 3600
```

- **Commands** are lists run without a shell, in a clean checkout of the landed commit. `cwd` is relative to it. `{sha}`, `{run_id}` and `{helper}` (the ship scripts folder) are filled in.
- **`verify`** only reads. It prints one JSON object with the exact `sha` and `"deployed": true` (deploy) or `"published": true` (publish). Add `version`, `build`, `id`, `deployment` or `sha256` when the provider gives them; later checks must match. Ship repeats it for up to 10 minutes while a release spreads. No verifier? Write a small one, as in `~/src/capdash/scripts/release-status.mjs`.
- **`ci check` and `just check`** are skipped when `ci ship` already passed the same files, also after a squash merge, and nothing is built from them. They still run if a script in `scripts/` calls `ci status`.
- **Store steps:** a `[[publish]]` row with `production`, `submit` or `review` in its name or command waits for "submit it" (`--submit`). Everything else runs on "ship it". Put the test-track step before it.
- **Undo:** ship notes the Worker or Pages version that is live before a release. If a `[[smoke]]` page breaks after the deploy, it puts that version back. Give every site one smoke row for the page and one for its main action.
- **Private profile:** `<git dir>/ship/profile.toml` is used when the repo has no `ship.toml`.
- **Records:** `<git dir>/ship/` holds the current release, `runs/` for past ones and `logs/`. Copies of older releases are removed after each success, with any edits kept as a patch in `runs/`.

## Execution order

`--land` accepts only a confirmed `ci ship --json` merge whose remote tree matches the checked PR head. For a pending merge, inspect the PR and wait for its actual merge SHA. Do not rerun landing.

Preparation stays serial. Adjacent root checks matching plain `[[stages]]` entries in the landed `ci.toml` (only `name` and `cmd`) run together, up to four at once. Other commands, including builds outside that set, form barriers. A failed group blocks all writes. The release repeats checks that prepare artifacts, even after CI passed.

`--submit` requires a completed release and rechecks test receipts before writing. Each store command must promote the tested identity. Never configure an upload that rebuilds the tested app as a promotion.

## Build a Worker once

Capdash and Daybook use `ci_build` in place of `prepare` and `checks`. List every required stage name, including setup and build. Keep the actual commands in `ci.toml`. Only opt in when the output depends on the committed tree and locked packages, with the commit ID supplied at deploy. External data needs a deterministic generator like Daybook’s.

```toml
artifacts = [".cloudflare/output"]
ci_build = ["setup", "typecheck", "unit", "build"]
# Only for a project that runs this generator in CI
generated = { argv = ["node", "scripts/git-ships.mjs"], path = "worker/generated/git-ships.json" }

[deploy]
mode = "command"
argv = ["cf", "deploy", "--prebuilt", "--message", "{sha}"]
verify = ["node", "scripts/release-status.mjs", "{sha}"]
```

Install the matching local CI and skill first. Keep the global cf CLI aligned with the lockfile. Full CI runs on a cache miss use a fresh checkout. Fast hooks never prepare a release. Ship checks the landed tree, tools, generator output and artifact bytes. A miss or a build over an hour old triggers one clean rebuild. Only the latest successful bundle lives in Git’s private ship directory. The release always uses a fresh checkout and reads the live provider again. Native binaries and store submissions stay on their existing paths.
