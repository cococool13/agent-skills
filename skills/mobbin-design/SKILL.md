---
name: mobbin-design
description: "Use when researching or designing UI from real app and website references before implementing; prefer over refero-design when Mobbin MCP is connected. Skip for pure backend or non-UI code."
---
# Mobbin Design

Ground UI work in real iOS, Android, web app, and website references from Mobbin before drawing or coding. Prefer Mobbin whenever connected; use `refero-design` only when Mobbin lacks a pattern. If Mobbin MCP is unavailable, say so and use user-provided references, Stacks, or bundled craft—never fall back silently to generic model taste.

## Rules

- **Brief first:** Before searching, lock target, audience, platform, primary goal, tone, constraints, and which layers you need (`screens`, `flows`, `sections`). Ask only if missing details would materially change the design.
- **Tight searches:** Combine layers (`search_screens`, `search_flows`, `search_sections`) with 2–4 precise queries; stay well inside the ~60 req/min limit and stop at 3–6 strong hits.
- **One dominant direction:** Never average conflicting references into a safe middle. Pick one primary direction and borrow only narrow secondary details.
- **Traceable choices:** Every major layout, token, and interaction decision must cite a Mobbin reference, the user's brief, or a named craft reference.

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
