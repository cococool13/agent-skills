# Hooks

A hook is a program the client runs at an event. It gets JSON on stdin and answers in JSON.

| Client | Your config | Events | Shell command arrives as | To block |
| --- | --- | --- | --- | --- |
| Claude Code | `hooks` in `~/.claude/settings.json` | `PreToolUse`, `Stop` | `tool_input.command`, tool `Bash` | `hookSpecificOutput` below; also allows `"ask"` |
| Codex | `~/.codex/hooks.json` | `PreToolUse`, `Stop` | the same; `exec_command` matches `Bash` | the same, but only `"deny"`. `"ask"` or a top-level `decision` fails open |
| Cursor | `~/.cursor/hooks.json`, `"version": 1` | `beforeShellExecution`, `stop` | top-level `command` | `{"permission": "deny", "user_message": "...", "agent_message": "..."}` |
| Grok | `~/.grok/hooks/*.json` | `PreToolUse` | tool `run_terminal_command` | same as Claude Code |

A project's own hooks sit in the same path inside the repo. Claude Code, Codex and Grok share this shape:

```json
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "/absolute/path/guard.py", "timeout": 10}]}]}}
```

```json
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "What to do instead."}}
```

Cursor lists `{"command": "./hooks/guard.py", "timeout": 10}` straight under the event, run from `~/.cursor/`. Grok does not import the others' hooks; it runs `~/.grok/hooks/safety.json`.

Formats change. Check [Claude Code](https://code.claude.com/docs/en/hooks), [Codex](https://learn.chatgpt.com/docs/hooks) or [Cursor](https://cursor.com/docs/hooks) before relying on a field not shown here.

## The shared hooks

`scripts/hooks/` is one Rust program installed under five names in `~/.agents/hooks/`, read-only and locked: `guard-shell.py`, `deny-env-read.py`, `session-budget.py`, `stop-check.py`, `lint-dirty.py`. Change the source, add a test, then run `scripts/sync-hooks.sh`, which builds, tests, installs and tests again.

A hook runs on every command, so keep it under 20 ms (`scripts/bench-hooks.py --check`). Two Stop hooks that both run checks will take turns forever; keep one.

## Prove it

1. `python3 scripts/validate_hook_config.py --client <claude|codex|cursor|grok> <config.json>`
2. Pipe sample JSON through it: one that must pass, one that must be blocked, one malformed. Never use a real secret or a destructive command as the sample.
3. Trigger it once in a fresh session of that client.
