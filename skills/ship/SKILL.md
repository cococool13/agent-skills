---
name: ship
description: "Ship it, submit it, ship everything, deploy, undo, review PRs, test sites, compare prices or clear gitleaks blocks."
---

# Ship

**Ship** lands finished work, releases sites, servers and Mac downloads, and sends apps to TestFlight and Play internal. **Submit** promotes tested builds to stores. **Deploy X** runs only X’s command. For [review](references/review.md), [site testing](references/site-test.md), [prices](references/stack-check.md) or [gitleaks](references/gitleaks.md), follow just that guide.

## 1. Choose once

Run [ship.py](scripts/ship.py) from the project alongside reading its instructions and release notes.

```sh
python3 ~/.agents/skills/ship/scripts/ship.py
```

Use this checkout’s script when testing changes. Include this chat’s work and READY branches. Exclude secrets, unrelated edits, drafts, conflicts and unresolved failures. Cover every target, including [Android](references/native.md). Run independent BEFORE RELEASE checks together. Fix prices in code. Update versions, builds, docs, changelog, store notes and screenshots as needed. Commit with `Rollback:`, `Observability:` and `Risk:`, without AI credit.

## 2. Run NEXT through verification

| State | Action |
| --- | --- |
| Committed [profile](references/profile.md) | `ship.py --land` |
| Already merged | `ship.py --landed <full-sha>` |
| No profile | `ci ship`, confirm merge, cover [Cloudflare](references/cloudflare.md) and [native](references/native.md) targets |
| Submit | `ship.py --submit`, then missing stores once |

Run in a managed background session. After ACCEPTED, Cohen can move on. Keep monitoring through completion. CI prepares eligible builds automatically. Never force push, bypass hooks, expose secrets, delete unmerged work or repeat an uncertain write. Ask only for spending, live price changes, data loss or access only Cohen can provide. Check the provider, then `--resume` within authorization. Only if the sole uncertain operation never ran, use `--landed <sha> --supersede`.

Finish outside targets. Exercise the main action in Aside or the app. Undo broken sites with `--undo` unless restored. Store uploads are irreversible. Fix failures and continue. Land packaging edits once without republishing. For agent-skills run `skills install && skills check`, for Mecca `mecca sync-clients --status`. Run `--clean` when listed. Report live links, builds, submissions, omissions and blockers separately.

**Ship everything** starts with `--everything`. Share the list. Skip docs, tests and feed-only updates. Land serially, confirm each checked tree and overlap releases with `--landed`. Report once.
