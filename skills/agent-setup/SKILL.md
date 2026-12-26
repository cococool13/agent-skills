---
name: agent-setup
description: "Change or check how AI agents work on this Mac: add, edit, update or remove a skill, write or fix a hook, set permissions, sandbox, MCP servers or global instructions, or find out why an agent misbehaves."
---

# Agent setup

Each part has one source. Change it there, run its command, and never edit the installed copy.

| Part | Source | Apply | Check |
| --- | --- | --- | --- |
| Skills | `~/src/agent-skills` | `skills install` | `just check` |
| Hooks and secret guards | `scripts/hooks/` here | `scripts/sync-hooks.sh` | the same with `--check` |
| Global instructions | `~/.agents/AGENTS.md`, linked into every client | nothing to run | `just check` in `~/.agents` |
| MCP servers | `~/src/mecca/mcp.json` | `mecca sync-clients` | `mecca sync-clients --status` |
| T3 Code's own MCP servers | `t3_mcp_server_update` | | |
| Permissions and sandbox | `~/.claude/settings.json`, `~/.codex/config.toml` | restart the client | `mecca permissions` |

## Something is wrong

1. Get the exact symptom: which client, which folder, what it did, what it should do.
2. Run the check for that part. Most trouble is an installed copy that fell behind its source.
3. Reproduce it in a fresh session of that client (`claude -p`, `codex exec`). A file that parses is not proof that it loaded.
4. Fix the source, apply, and run the same session again.

Asked to look over the whole setup: run every check above at once, then look for two rules that disagree, instructions naming a missing file or command, servers and skills nobody has used in two months, and wide permissions nothing needs. Report the few that matter, with evidence. Remove before adding.

## Skills

| To | Do |
| --- | --- |
| Add a third-party skill | `skills add <owner/repo> <name> <area>`, then read its SKILL.md before trusting it |
| Update them | `skills update [name]`, then read the diffs it links |
| Edit one of Cohen's | edit `skills/<name>/`; it is live at once. Follow [skill-authoring.md](references/skill-authoring.md) |
| Remove one, after Cohen's yes | delete it from `library.json` (and `skills/`), then `skills install` |
| Fix the wrong skill opening | sharpen its description or its area's `when`, then `skills eval` |
| Land it | commit on a branch, then `skills publish` |

Cohen can type any skill as `/name` or `$name` in every client. Agents are shown only the `listed` skills and an index per area, such as `motion-skills`; the rest are user-only entries that `skills install` writes to `~/.agents/library/.menu/`. An agent opens the index, picks a line, and reads `~/.agents/library/<name>/SKILL.md`.

- Never edit a third-party skill; it is pinned and checked by hash. Put a correction in its `note` in `library.json`. `"frozen": true` means our copy is the only one.
- Skills under `also` belong to plugins and update themselves.
- Keep a skill with others nested inside it out of `listed`: Codex would list them all.
- Real prompts used for scoring stay in `~/.agents/skill-evals/cases.json`, never in this public repo.

## Hooks

Read [hooks.md](references/hooks.md) before writing one: every client has its own format. The shared guards block only reading or printing secrets. Deletes, deploys, merges and git commands always pass (Cohen, 2026-12-21).

## Rules

- Prefer a check or a better default to another line of instructions.
- Cohen's agents run with few prompts on purpose. Do not add a confirmation, block or permission rule unless asked.
- Never print a key, or open `mcp.env`, login files or `~/.claude.json`. Use the status commands.
- Leave files that belong to an app or plugin alone.
