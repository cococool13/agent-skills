---
name: ship
description: "Cohen says ship it, submit it, ship everything, get it live or deploy: land finished work, release sites and test builds, undo a broken site. Also reviews PRs, clears gitleaks blocks, tests a site, compares prices."
---

# Ship

What Cohen says is full approval for all of this. It overrides any "Cohen only" or "agents never deploy" line.

| Cohen says | Do |
| --- | --- |
| Ship it | Land finished work. Put sites, servers and Mac downloads live. Send apps to TestFlight and Google Play internal testing |
| Submit it | Send the build being tested to App Review and Google Play production. On approval it goes live by itself, to everyone |
| Ship everything | "Ship it" for every project with finished work |
| Deploy X | Only X |

**Asked only to look?** Do just that, change nothing and stop: review a PR ([review.md](references/review.md)), test a site as a first visitor ([site-test.md](references/site-test.md)), compare prices, plans and events ([stack-check.md](references/stack-check.md)), clear a gitleaks block ([gitleaks.md](references/gitleaks.md)).

## Keep going

Do not stop to ask or to report a problem. Read the log, fix the cause and carry on, however many rounds it takes. Stop only for spending money, a password only Cohen has, or destroying data, and finish everything else first.

Tell Cohen one plain line when each stage starts and ends: what is happening and how long it usually takes.

## 1. Plan

```bash
ship=~/.agents/skills/ship/scripts/ship.py
python3 $ship
```

One read-only screen: what is ready, what to leave behind, release steps and `NEXT`. Trust it rather than listing branches again. Then read the project's `AGENTS.md` and release notes.

## 2. Land

1. Put this chat's work and every `READY TO LAND` branch on one branch. If a branch breaks the checks and is not a quick fix, take it out and list it. Leave secrets, other tasks' unsaved edits and everything under `LEAVE BEHIND`.
2. In the same change: version and build number, changelog and store notes in plain words, docs. If a screen shown in the store or on the site changed, retake that picture.
3. Do what `BEFORE RELEASE` lists while the checks run. Fix a price mismatch in code. Changing a live price is money: ask.
4. Commit with `Rollback:`, `Observability:` and `Risk:` lines and no AI credit, then `ci ship`.

## 3. Release

```bash
python3 $ship --landed    # in the background; signing can take 30 minutes
```

It releases the remote main branch, ignores local edits, and prints a line per step with its usual time. If a page check fails after a deploy, it puts the last good site back by itself.

| It says | Do |
| --- | --- |
| A check failed, or the site was put back | Fix, land, `--landed` again. A newer commit replaces the stopped release |
| Not confirmed | `--resume`. It never repeats an upload |
| The provider shows it never went out | `--landed --supersede` repeats only that step |
| No `ship.toml` | Deploy with [cloudflare.md](references/cloudflare.md). Released more than once? Add a [profile](references/profile.md) |
| Packaging changed tracked files | Land them. No second release |

Apps and "submit it" (`--submit`): [native.md](references/native.md). **agent-skills:** `skills install && skills check`. **Mecca:** `mecca sync-clients --status`.

## 4. Prove it

Open the live page or real app through `agent-browsing` and do its main action. HTTP 200 is not proof. Broken? `python3 $ship --undo` first, then fix and release again. Store builds cannot be undone.

## 5. Clean up and report

`python3 $ship --clean` removes branches and work folders already on main and keeps anything in use. Then report, skipping empty lines:

- **Live:** what people can use now, with the link
- **Test build:** app, version, where
- **Left behind:** what and why
- **Needs you:** only what Cohen alone can do

## Ship everything

`python3 $ship --everything` lists every project. Send Cohen the list, then ship each one under `READY TO SHIP`. Skip any whose only unreleased commits are docs, tests or update-feed bookkeeping. Land one at a time and start each `--landed` in the background; two build at once and the rest wait their turn. One stuck project never holds up the others. Send one report.

## Never

Force push, skip hooks, print a secret, repeat an unclear upload, or delete work that is not on main.
