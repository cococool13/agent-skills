---
name: neon-writer
description: "Draft net-new user-facing product, UI, App Store, or marketing copy via Gemini 4 Neon. Not for code, chat, or editing existing personal prose (human-writing)."
---

# Neon writer

The host agent owns facts, structure, and code. Gemini 4 Neon owns the words a user reads.

## Routing boundary
- Use **`neon-writer`** when drafting net-new user-facing product, UI, App Store, landing, release-note, or marketing copy.
- Use **`human-writing`** when editing existing prose, notes, DMs, X posts, or personal Cohen messages.
- Use **`doc-style`** for typeset `.docx`, PDF, Google Docs, or HTML report layout.

## Steps
1. **Gather the facts.** Record what the screen or page does, who reads it, hard limits (character counts, App Store field limits, legal or price text that must stay word for word), and any existing strings. Don't draft the copy yourself yet.
2. **Send to Neon using the first available backend:**
   - **Backend A (MCP tool, when available):** Call the Gemini MCP server's `generate_content` tool (`mcp__gemini__generate_content` in Claude Code) with:
     - `model`: `"gemini-4-neon"` (always pass it)
     - `systemInstruction`: `{"parts":[{"text": <the whole of brief.md in this folder, verbatim>}]}`
     - `contents`: one user turn with, in this order: context, the facts as a short list, the current strings, then the exact deliverable and output format (for strings, ask for `key: text` lines only).
     - `generationConfig`: `{"thinkingConfig":{"thinkingLevel":"MEDIUM"}}`. Use `LOW` for a single label. Don't set `temperature`, `topP`, or `topK` (Neon rejects or ignores them).
     - Read the text from `candidates[0].content.parts[*].text`, skipping parts marked `thought`.
   - **Backend B (CLI fallback, when MCP tool is unavailable):** Run [scripts/neon_draft.py](scripts/neon_draft.py) (which calls `gemini-api` CLI or the Gemini REST endpoint via `GEMINI_API_KEY` without printing secrets):
     ```bash
     python3 "$HOME/.agents/skills/neon-writer/scripts/neon_draft.py" --prompt-file request.txt --thinking MEDIUM
     ```
   - **Backend C (Immediate local fallback):** If neither the MCP tool nor a configured Gemini CLI/key is available, do **not** retry missing tools. State in one line that Neon is unavailable, draft directly with `human-writing` following [brief.md](brief.md), and label the draft `"Host agent draft, Neon unavailable"`.
3. **Run deterministic output check:**
   ```bash
   python3 "$HOME/.agents/skills/neon-writer/scripts/check_neon_output.py" output.txt --max-chars 160
   ```
   (Omit `--max-chars` if no character cap applies.)
4. **Verify facts only.** Check names, numbers, prices, features, limits, legal text, and any `[missing: ...]` markers. Fix wrong facts or send back once with the correction. Never restyle Neon's wording — Neon's voice and rhythm are the reason for routing there, and host-agent rewrites reintroduce generic model phrasing.
5. **Deliver.** Use the text. When showing it, state whether it came from Neon or the host-agent fallback.

## If a live Neon call fails
For an empty reply, transient API error, or refusal from an available backend, retry once with the same request. If it fails again, fall back immediately to Backend C (`human-writing` + [brief.md](brief.md)) and mark it `"Host agent draft, Neon unavailable"`.

Files: [brief.md](brief.md), [scripts/neon_draft.py](scripts/neon_draft.py), [scripts/check_neon_output.py](scripts/check_neon_output.py).
