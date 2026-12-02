---
name: deploy-cloudflare
description: "Use when deploying to Cloudflare Pages or Workers, configuring Wrangler, or verifying a Cloudflare deploy. Manual invocation recommended for prod. Not for full repo merge/release (ship)."
disable-model-invocation: true
user-invocable: true
---

# Deploy to Cloudflare

Read the project's `AGENTS.md` and `wrangler.jsonc`/`wrangler.toml` first — they win on commands, project name, `--env`, and secrets. For account IDs, host mappings, and client-account boundaries, check `~/.agents/HOST-FACTS.md` ("Cloudflare & domains").

## Pre-deploy

1. Run read-only config and tree check:
   ```bash
   python3 ~/.agents/skills/deploy-cloudflare/scripts/predeploy_check.py .
   ```
2. Run `bash ~/.agents/skills/gitleaks-preflight/scripts/preflight.sh` — must pass before deploy.
3. Run the project's verify/build gate (`just check`, `npm run verify:full`, `pnpm build`, etc.).
4. Confirm Wrangler targets the expected account: `npx wrangler whoami`.
5. For **Workers Static Assets only** (`assets.directory` configured), verify `.assetsignore` excludes `.env*`, `_archive/`, and `*.md`.

## Deploy commands

Prefer the project's release/deploy script over ad-hoc Wrangler flags.

- **Pages** (`pages_build_output_dir`):
  ```bash
  npm run build   # match the repo's package manager
  npx wrangler pages deploy <outdir> --project-name=<name> --branch=main
  ```
- **Workers static assets** (`assets.directory`): `npx wrangler deploy`
- **Workers apps / multi-env**: pass the explicit `--env <env>` (or run `npm run deploy` / `opennextjs-cloudflare deploy`). A bare deploy can overwrite a scratch Worker or miss the target environment.
- **DNS / Access / D1 / KV / R2 / Email**: use Cloudflare Code Mode MCP (`search`, then `execute`; pass `account_id` when required).

## Secrets

Never put secrets in `wrangler.jsonc`/`wrangler.toml`. Set via Wrangler (name vars only; never print values):

```bash
npx wrangler pages secret put <NAME> --project-name=<name>
# or
npx wrangler secret put <NAME>
```

## Verify & common failures

Open the deployed URL in a real browser (`agent-browsing` / Ardia or built-in browser pane) and confirm the rendered change, not just HTTP 200. Watch for: missing `--env` or wrong `--project-name`, deploying from a preview worktree sharing a live Worker name, missing `nodejs_compat` / stale `compatibility_date`, stale CSP/`_headers` hashes, or incomplete `.assetsignore` on Workers Static Assets.

## Report

- Deployed URL (`workers.dev`, `pages.dev`, or custom domain)
- Version or deployment ID
- Target Cloudflare account (name/ID from `wrangler whoami`)
- Browser verification result (or explicit note that browser verification did not run)
- Rollback command (e.g., `npx wrangler rollback` or previous Pages deployment ID)
