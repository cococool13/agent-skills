---
name: create-hook
description: "Create, edit, or repair lifecycle hooks for Codex, Cursor, Claude Code, or Grok. Do not use for git hooks (lefthook), React hooks, or full stack audits (ai-stack-audit)."
---

# Create or repair hooks

Identify the target client, event, scope, and intended behavior from the request. Inspect existing hook configuration before editing. Hook formats differ between clients; renaming a client in another client's config does not convert the format.

## Canonical shared guard source & deployment

On Cohen's machine, the canonical source for shared guard hooks lives in `~/src/agent-skills/skills/maintain-skill-library/scripts/hooks/` (including the Rust multi-call crate `scripts/hooks/agent-hooks/`). The guards block only reading or printing secrets; deletes, deploys, merges and git commands always pass (Cohen, 2026-12-21).

- **Installed runtime copies**: `~/.agents/hooks/` (`agent-hooks`, hard-linked as `guard-shell.py`, `deny-env-read.py`, `session-budget.py`, `stop-check.py`, `lint-dirty.py`), mode `500` and immutable (`chflags uchg`). Never hand-edit files in `~/.agents/hooks/`.
- **Deployment**: Edit in the canonical repo, then run `~/src/agent-skills/skills/maintain-skill-library/scripts/sync-hooks.sh`. It builds `cargo build --release`, stages hard-links, runs `test_guard.py`, `test_shared_hooks.py`, and `--selftest`, lifts `chflags nouchg`, installs to `~/.agents/hooks/`, restores `chflags uchg`, and re-verifies installed copies.

## Locations and formats

| Client | User configuration | Project configuration |
| --- | --- | --- |
| Codex | `~/.codex/hooks.json` | `.codex/hooks.json` |
| Cursor | `~/.cursor/hooks.json` | `.cursor/hooks.json` |
| Claude Code | `~/.claude/settings.json` under `hooks` | `.claude/settings.json` under `hooks` |
| Grok | `~/.grok/hooks/*.json` | `.grok/hooks/*.json` |

### Codex

Read the [official Codex hook docs](https://learn.chatgpt.com/docs/hooks) before changing version-sensitive behavior. Codex uses PascalCase event names, matcher groups, and nested handlers:

```json
{
  "hooks": {
    "PreToolUse": [{
      "matcher": "Bash",
      "hooks": [{"type": "command", "command": "/absolute/path/guard.py", "timeout": 10}]
    }]
  }
}
```

`exec_command` matches `Bash`. Shell arguments arrive under `tool_input.command`. Return only supported fields:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Explain why the operation is blocked."
  }
}
```

Codex rejects `permissionDecision: "ask"` and legacy top-level `decision: "allow"` / `"deny"` (unsupported output can fail open). A hook that must stop for approval should return `deny` with an actionable reason. Review changes with `/hooks` in the CLI or desktop hook settings.

### Cursor

Read [Cursor's hook docs](https://cursor.com/docs/hooks). Cursor uses schema version `1` and camelCase events (`~/.cursor/hooks/` links to `~/.agents/hooks/`):

```json
{
  "version": 1,
  "hooks": {
    "beforeShellExecution": [{"command": "./hooks/guard.py", "timeout": 10}]
  }
}
```

User-hook commands run relative to `~/.cursor/`; project-hook commands run relative to the project root. Shell input has a top-level `command`. A gating hook returns `{"permission": "allow"|"deny"|"ask", "user_message": "...", "agent_message": "..."}`. Matchers use JavaScript regular expressions. Set `failClosed` only where the policy requires it.

### Grok

Grok does **not** import Cursor or Claude hooks (`[compat.cursor] hooks` and `[compat.claude] hooks` remain `false` because Cursor's reply format does not block in Grok). Instead, Grok runs `~/.grok/hooks/safety.json` against the shared scripts in `~/.agents/hooks/`, using PascalCase `PreToolUse` with Grok tool names (`run_terminal_command`, `read_file`, `grep`, `write`, `search_replace`) and Claude-compatible `hookSpecificOutput` responses.

### Claude Code

Read [Claude Code's hook reference](https://code.claude.com/docs/en/hooks). Preserve existing settings outside `hooks`. Claude uses PascalCase event names and nested matcher groups like Codex, and supports `hookSpecificOutput.permissionDecision: "ask"`.

## Verify the repair

1. Validate config syntax, matcher regexes, and Codex output restrictions:
   `python3 scripts/validate_hook_config.py --client <codex|cursor|claude|grok> <config.json>`
   (or `--check-output <output.json> --client codex` to catch illegal `permissionDecision: "ask"` / legacy top-level `decision`).
2. Check executable permissions, interpreter availability, paths, event names, and trust status.
3. Exercise scripts with synthetic stdin for allow, deny, and edge cases. Never read real secrets or run destructive commands to test protection.
4. For shared hooks, run `test_guard.py` and `test_shared_hooks.py` via `sync-hooks.sh` and confirm each client's response contract independently.
5. Trigger a harmless real event in a fresh session of the target client to confirm runtime loading, and report any unverified runtime step.

Keep repairs in user-owned source. Preserve unrelated hooks and settings, and leave provider-managed bundles intact.
