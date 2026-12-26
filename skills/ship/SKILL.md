---
name: ship
description: "Ship it, submit it, ship everything, deploy, undo, review PRs, test sites, compare prices or clear gitleaks blocks."
---

# Ship

**Ship** lands finished work and releases it: sites, servers and Mac downloads live, apps to TestFlight and Play internal. **Submit** sends those tested builds to the stores. **Deploy X** runs only X's command. For [review](references/review.md), [site testing](references/site-test.md), [prices](references/stack-check.md) or [gitleaks](references/gitleaks.md), follow just that guide.

## 1. Plan

Run `python3 ~/.agents/skills/ship/scripts/ship.py` in the project. It changes nothing, checks what a survey by hand would, and ends with `NEXT:`.

- Take this chat's work and READY branches. Leave drafts, conflicts, unfinished work, secrets and edits this chat did not make.
- Do everything under BEFORE RELEASE together. Fix prices in code.
- Update the version, build, docs, changelog, store notes and screenshots where the project keeps them.
- `ci ship` needs `Rollback:`, `Observability:` and `Risk:` in the commit. No AI credit.

## 2. Release

| State | Run as a background task. Its end wakes you, so never poll |
| --- | --- |
| `ship.toml` | `ship.py --land`: check, merge, release, prove, clean up |
| Already merged | `ship.py --landed` |
| No `ship.toml` | `ci ship`, confirm the merge, then [Cloudflare](references/cloudflare.md) and [native](references/native.md) |
| Submit | `ship.py --submit`, then missing stores once |
| Everything | `ship.py --everything` and share the list. Skip projects where only docs, tests or feeds changed. Land one at a time, then start every `--landed` together |

After ACCEPTED, Cohen can move on; you finish the job. If it stops, fix the cause in the log it names. `--resume` continues. For an unconfirmed step, check the provider first; use `--landed <sha> --supersede` only if it never went out. A new fix needs `--land`. Broken sites are put back; otherwise use `--undo`. Store uploads cannot be undone.

Never force push, bypass hooks, expose secrets, delete unmerged work or repeat an uncertain write. Ask only for spending, live price changes, data loss or access only Cohen has.

## 3. Finish

Try the main change in Aside or the app. Do the targets `ship.toml` leaves out, and land files that packaging changed without releasing again. For agent-skills run `skills install && skills check`, for Mecca `mecca sync-clients --status`. Report live links, builds, submissions, omissions and blockers once.
