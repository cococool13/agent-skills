---
name: mobbin-design
description: "Use when researching or designing UI from real app and website references before implementing; prefer over refero-design when Mobbin MCP is connected. Skip for pure backend or non-UI code."
---
# Mobbin Design

Ground UI work in real iOS, Android, web app, and website references from Mobbin before drawing or coding. Prefer Mobbin whenever connected; use `refero-design` only when Mobbin lacks a pattern. If Mobbin MCP is unavailable, say so and use user-provided references, Stacks, or bundled craft—never fall back silently to generic model taste.

## Rules

- **Brief first:** Lock target, audience, platform, primary goal, tone, constraints, and needed layers (`screens`, `flows`, `sections`) before searching — broad queries burn rate-limit budget and return mismatched patterns. Ask only when platform, primary flow, or tone is missing and cannot be read from the repo or `DESIGN-PREFS.md`.
- **Tight searches:** Combine layers (`search_screens`, `search_flows`, `search_sections`) across 2–4 queries max, stop at 3–6 strong hits, and never exceed 15 req/min (~60 req/min API ceiling) or paginate past 6 hits.
- **One dominant direction:** Never average conflicting references into a safe middle — blending incompatible systems strips hierarchy and produces generic UI. Pick one primary direction and borrow at most 1–2 narrow secondary details.
- **Traceable choices:** Every major layout, token, and interaction decision must cite a Mobbin reference, the user's brief, or a named craft reference — this prevents silent drift back to generic model defaults.

## Mandatory output (`DIRECTION.md`)

Synthesize findings into `DIRECTION.md` (or the project's design note) before implementing:

```text
References (3–6): [name + link — one line on what was taken]
Primary reference/direction: [one dominant source]
Preserve: [3–5 traits that must survive: canvas, type, accent, layout, density, media]
Borrow only: [1–2 specific secondary details]
Reject: [defaults or averages that would collapse the direction]
```

## References

- Tool schemas, auth, rate limits, and error recovery: [references/mcp-tools.md](references/mcp-tools.md)
- Step-by-step search and synthesis loop: [references/research-workflow.md](references/research-workflow.md)
