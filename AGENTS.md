# agent-skills

Personal agent skills library. Installed to `~/.agents/skills` via the skills CLI.

## Commands

```bash
scripts/check.sh
python3 -m unittest discover -s skills/ship/scripts -p 'test_*.py'
python3 -m unittest discover -s skills/maintain-skill-library/scripts -p 'test_*.py'
python3 skills/repo-upgrade/scripts/preflight.py --selftest && python3 skills/repo-upgrade/scripts/scan.py --selftest
python3 skills/maintain-skill-library/scripts/audit-context.py
python3 skills/maintain-skill-library/scripts/apply-instruction-overrides.py --check
```

## Structure

- `skills/<name>/SKILL.md` — one folder per skill
- Edit `skills/` in this checkout. After authorized publication, run the update workflow in `skills/maintain-skill-library/SKILL.md`; the local LaunchAgent runs weekly (Monday 10:00) and updates tracked skills to latest via `npx -y skills@latest`. Guard hooks: edit `skills/maintain-skill-library/scripts/hooks/`, then run `skills/maintain-skill-library/scripts/sync-hooks.sh`.
- Install named skills with `npx -y skills@latest`. Third-party skills are installed from their upstream repos, never copied here. Compare lock ownership, local overlays and source/install diffs before replacement. A missing lock entry is unknown origin.

Not a deploy target. No wrangler.
