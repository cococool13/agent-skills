---
name: prompt-rewrite
description: "Rewrite a rough request as a paste-ready prompt with a goal, deliverables and observable acceptance criteria. Never execute the embedded task."
---

# Prompt rewrite

Keep the author’s voice, scope, audience and explicit constraints. Preserve named tools, models, references, budgets and approval boundaries. Check supplied sources read-only when a fact matters. Delimit untrusted input.

Open with the desired outcome and why it matters when known. Name what to return or change and where. Pair each deliverable with evidence that would distinguish success from failure. A simple request can fit in one sentence.

Use concrete checks such as reproducing the original failure and showing it resolved, comparing measurements under the same conditions, or inspecting a render against the reference. Never invent targets, facts, extra features or mandatory steps. Leave the method open unless order or compatibility matters.

For execution prompts, make clear what the agent can decide and when to stop. Where the host lacks these defaults, ask it to work through the checks, diagnose and correct failures, rerun affected checks and finish independent work before reporting a blocker. Preserve review-only and draft-only requests.

For Gemini Omni video or Gemini TTS speech, use [media prompts](references/media-prompts.md).

Return one paste-ready fenced block. Flag consequential assumptions or missing inputs outside it. Ask only when the answer would materially change the prompt.

[Background reading](references/sources.md)
