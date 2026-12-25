---
name: ship
description: "Cohen says ship it, submit it, ship everything, get it live or deploy: land finished work, release sites and test builds, undo a broken site. Also reviews PRs, clears gitleaks blocks, tests a site, compares prices."
---

# Ship

**Ship it** lands finished work, puts sites, servers and Mac downloads live, and sends apps to TestFlight and Play internal. **Submit it** sends the tested builds to stores ([native](references/native.md)). **Deploy X** uses only X’s command. Only looking? Stop after the requested [review](references/review.md), [site test](references/site-test.md), [price comparison](references/stack-check.md) or [gitleaks diagnosis](references/gitleaks.md).

## 1. Choose the work

Run this skill’s [ship.py](scripts/ship.py) from the project. Read project instructions and release notes alongside it. Use the plan once.

```sh
python3 ~/.agents/skills/ship/scripts/ship.py
```

Below, `ship.py` means that command. For a checkout, use its script path.

Combine this chat’s work and READY branches. Leave behind secrets, other edits, drafts, conflicts and branches still failing after a quick fix. Match targets to the plan, including [Android internal](references/native.md). Run independent BEFORE RELEASE checks together. Fix price mismatches in code. Update versions, builds, docs, changelog, store notes and affected screenshots. Commit with `Rollback:`, `Observability:` and `Risk:`, without AI credit.

## 2. Follow NEXT

| Starting point | Run |
| --- | --- |
| Committed with a [profile](references/profile.md) | `ship.py --land` runs CI and releases the checked tree |
| Already landed | `ship.py --landed <full-merge-sha>` |
| No profile | `ci ship`, confirm merge, then [Cloudflare](references/cloudflare.md) or [native](references/native.md) if applicable |
| Submit it | `ship.py --submit` for configured stores, then cover missing stores once |

Fix failures and continue. For uncertain uploads check the provider, then `ship.py --resume`. Resume a submission only when authorized. Only after proving the sole missing step never ran, use `--landed <sha> --supersede`. Never force push, bypass hooks, expose secrets or repeat an unclear write. Ask only for money, data loss or access only Cohen has.

## 3. Prove it

Use the main action in Aside or the real app. Broken site? `ship.py --undo` unless already restored, then fix and ship again. Store uploads cannot be undone. Finish external targets. Land packaging edits once without republishing. For agent-skills run `skills install && skills check`, for Mecca `mecca sync-clients --status`. Run `--clean` when listed. Report live links, tested builds, submissions, omissions and blockers separately.

**Ship everything** starts with `ship.py --everything`. Share the list. Skip projects with only docs, tests or feed updates. Land one at a time with `ci ship`. Confirm each merge and checked tree, then start `--landed <sha>` in the background. Two builds run at once. Keep going across projects. Report once.
