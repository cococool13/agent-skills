---
name: neon-writer
description: "Use when drafting user-facing prose (UI copy, App Store text, landing copy, emails, release notes) routed through Gemini 4 Neon. Not for code or chat."
allowed-tools: mcp__gemini-aistudio__generate_content
---

# Neon writer

Claude owns facts, structure and code. Neon owns the words a user reads.

## Steps
1. Gather the facts: what the screen or page does, who reads it, hard limits (character counts, App Store field limits, legal or price text that must stay word for word), and the existing strings. Don't write the copy yourself.
2. Call `mcp__gemini-aistudio__generate_content` with:
   - `model`: `"gemini-4-neon"` (always pass it)
   - `systemInstruction`: `{"parts":[{"text": <the whole of brief.md in this folder, verbatim>}]}`
   - `contents`: one user turn with, in this order: context, the facts as a short list, the current strings, then the exact deliverable and output format (for strings, ask for `key: text` lines only).
   - `generationConfig`: `{"thinkingConfig":{"thinkingLevel":"MEDIUM"}}`. Use `LOW` for a single label. Don't set temperature, topP or topK (Neon rejects or ignores them).
3. Read the text from `candidates[0].content.parts[*].text`, skipping parts marked `thought`.
4. Check Neon's output for facts only: names, numbers, prices, features, limits, and anything legal stay true to the source. Fix a wrong fact or send it back once with the correction. Don't restyle Neon's wording.
5. Use the text. When showing it, say it came from Neon.

## If Neon fails
Empty reply, error or refusal: retry once with the same request. If it fails again, say so in one line, write the copy yourself following brief.md, and mark it "Claude draft, Neon unavailable".
