# Deploy one Worker or site

The project's `AGENTS.md`, `package.json` scripts and config win over this page. Accounts and domains: `~/.agents/HOST-FACTS.md`. Release from the landed commit, not from edits.

1. `npx wrangler whoami` shows the account the project names.
2. Run the project's own deploy script if it has one. Otherwise:

| Config has | Run |
| --- | --- |
| `cloudflare.config.ts` | `cf build`, then `cf deploy --prebuilt --message <sha>` |
| `pages_build_output_dir` | build, then `npx wrangler pages deploy <dir> --project-name=<name> --branch=main` |
| `assets.directory` or `main` | build, then `npx wrangler deploy` |
| `env` sections | add `--env <name>` every time; without it another Worker gets the code |

3. Run D1 migrations before the code that needs them, and keep the old code working with the new schema.
4. Open the live page and use what changed.

Secrets: `npx wrangler secret put <NAME>` (Pages: `npx wrangler pages secret put <NAME> --project-name=<name>`). Names only, never values, never in config.

If it looks wrong: a missing `--env`, a preview checkout with the live Worker's name, an old `compatibility_date`, or a CSP hash that no longer matches.

**Undo:** `ship.py --undo` after a ship release. Otherwise:

- Worker: `cf workers deployments list --worker <name>`, then `cf workers deployments create --worker <name> --strategy percentage --versions '[{"version_id":"<last good>","percentage":100}]'`
- Pages: `cf pages deployments list --project-name <name>`, then `cf pages deployments rollback <last good> --project-name <name> --force`

Undo restores code, not a database.

Report the URL, the version ID, what you checked and how to undo it.
