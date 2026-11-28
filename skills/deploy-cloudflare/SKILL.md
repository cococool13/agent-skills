---
name: deploy-cloudflare
description: "Use when deploying a site or app to Cloudflare Pages or Workers, configuring Wrangler, or verifying a Cloudflare deployment. Manual invocation recommended for production deploys."
disable-model-invocation: true
user-invocable: true
---

# Deploy to Cloudflare

Default hosting is Cloudflare (Workers with static assets for new sites; keep existing Pages projects as Pages). Read the project's `AGENTS.md` and `wrangler.jsonc` first — they win on commands, project name, `--env`, and secrets.

For account IDs, host mappings, client-account boundaries, and retired projects on this machine, read `~/.agents/HOST-FACTS.md` (section "Cloudflare & domains") and `~/Projects/_ops/REPOS.md` before deploying.

## Account and MCP

- Confirm Wrangler targets the expected account before deploying: `npx wrangler whoami`.
- Use the Cloudflare Code Mode MCP (`https://mcp.cloudflare.com/mcp`) for DNS, Access, Workers, Pages, D1, KV, R2, and email operations (`search`, then `execute`; `docs` for documentation). Wrangler login cannot list DNS records; pass `account_id` on `execute` when required.
- Keep `cloudflare-bindings`, `cloudflare-builds`, and `cloudflare-observability` MCP servers disabled (they duplicate the Code Mode API as thousands of tools).

## Pick the mode from the repo

| Signal | Mode |
| --- | --- |
| `wrangler.jsonc` with `pages_build_output_dir` | **Pages** |
| `wrangler.jsonc` with `assets.directory` or Worker `main` | **Workers** (static assets or OpenNext/Express) |
| CI deploy script or push-triggered deploy | Prefer the project's release script over ad-hoc Wrangler flags |

## Pre-deploy

1. `git status` — commit or stash first.
2. `bash ~/.agents/skills/gitleaks-preflight/scripts/preflight.sh` — must pass before deploy.
3. Run the project's verify/build gate (`just check`, `npm run verify:full`, `pnpm build`, etc.).
4. Confirm Wrangler account: `npx wrangler whoami`.
5. Check `.assetsignore` so `.env*`, `_archive/`, and `*.md` are not uploaded.

## Deploy commands

### Pages

Pin `wrangler` in `devDependencies` and prefer the project's `npm run deploy`:

```bash
npm run build   # or pnpm build — match the repo's package manager
npx wrangler pages deploy <outdir> --project-name=<name> --branch=main
```

### Workers static assets

```bash
npx wrangler deploy
```

### Workers apps (OpenNext / multi-env)

Follow the project's deploy scripts (`npm run deploy`, `opennextjs-cloudflare deploy`, `wrangler deploy --env <env>`). Named `--env` values matter — a bare deploy can overwrite a scratch Worker or miss the target environment.

## Secrets

Never put secrets in `wrangler.jsonc`. Set them via Wrangler (name vars only; never print values):

```bash
npx wrangler pages secret put <NAME> --project-name=<name>
# or
npx wrangler secret put <NAME>
```

## Verify

Open the `workers.dev`, `pages.dev`, or custom-domain URL from the deploy output in a real browser using the `agent-browsing` skill (Ardia) or the host's built-in browser pane. Confirm the change on the rendered page, not just HTTP 200. If no browser connects, state that browser verification did not run.

## Common failures

- Missing `--env` or wrong `--project-name` deploying to a scratch Worker instead of the target site
- Deploying from a build/preview worktree that shares a live Worker name
- Missing `nodejs_compat` or stale `compatibility_date` on Workers apps
- Stale CSP / `_headers` hashes after editing inline scripts
- Uploading local secrets because `.assetsignore` was incomplete
