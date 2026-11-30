---
name: canvas
description: "Use when creating or editing a .canvas.tsx artifact or choosing an interactive artifact format. Routes to the active client's runtime; skip for plain code or static docs."
---

# Canvas routing

For visual design direction, follow `~/.agents/design-refs/DESIGN-PREFS.md` ("Tools, skills, and when"). This skill only picks the artifact runtime.

Determine the active client before selecting a format. Files installed by another client on this Mac do not establish runtime support.

| Client | Detection signal | Authoritative runtime / format | Verification |
| --- | --- | --- | --- |
| Cursor | Active Cursor session with its native canvas skill at `~/.cursor/skills-cursor/canvas/SKILL.md` | Read and follow Cursor's native canvas skill (SDK, location, compilation). Never copy it here. | Cursor's native canvas compile and preview tooling |
| Antigravity / Gemini | Active Antigravity session (`generative_ui` skill or artifact directory available) | Use `generative_ui` inline HTML widget or standalone HTML artifact in the session artifact directory | Inspect rendered widget/HTML and confirm no external asset failures |
| Codex / Claude Code / Grok | Active session in Codex, Claude Code, or Grok | Use artifact tools actually exposed in the current session (and any installed host skill). Never import `cursor/canvas` or promise Cursor preview. | Host's actual artifact preview/validation tool |
| Fallback (no interactive runtime) | No interactive artifact tool exposed in the active session | Save a single self-contained, offline-safe HTML file (inline CSS/JS/data, no external CDN fetches) to the session artifact directory or `./artifacts/<name>.html` (or Markdown for a text report) and link it | Verify file renders cleanly without network; never claim host compilation |

## Editing existing `.canvas.tsx` files

- Preserve the file's intended host and imports; do not rename Cursor APIs or create a parallel artifact just to satisfy another client.
- In non-Cursor clients, verify syntax/types with `tsc --noEmit` when TypeScript is available in the project, and explicitly state that Cursor's canvas runtime was unavailable rather than claiming the file was compiled or previewed.
- Honor an explicit format requested by the user, keeping data and content in one authoritative file.
