---
name: doc-style
description: "Format, cut, and check readable documents (briefs, reports, memos, .docx, PDF, Google Docs, HTML) in Long Read style. Not for code, chat, or short emails (human-writing)."
---
# Doc style

Every document goes through five steps, in this order. A document that still looks machine-made after styling skipped the first two.

1. **Cut.** Delete what the reader does not need and keep every fact: 30 to 50 percent of a padded narrative, 10 to 30 of a fact-dense reference.
2. **Write plain.** Replace stock phrases with specific sentences — stock phrases signal boilerplate and make readers skim past real facts.
3. **Structure.** Max one heading per 2–4 paragraphs (no single-sentence orphan sections), one idea per paragraph, tables only for tabular data — heading-heavy docs fragment a narrative into a slide deck.
4. **Style.** Build it in the Long Read look: EB Garamond, black text, oxblood `#7B2D26` on links only, hairline tables, no fills, 1.25 in side margins — zero fills and one accent keep attention on typography and hierarchy instead of decorative boxes.
5. **Check.** Run `check_doc.py` on the finished file and fix every error before handing it over.

## References to load
- Always read [references/cut-and-copy.md](references/cut-and-copy.md) and [corrections.md](corrections.md) first.
- Load only the route file for your target format:
  - `.docx`, PDF, or Google Doc -> [references/routes-docx-gdocs.md](references/routes-docx-gdocs.md)
  - HTML page, Artifact, slides, or one-pager -> [references/routes-html-other.md](references/routes-html-other.md)
  - Manual styling or builder edits -> [references/visual-spec.md](references/visual-spec.md)

## Quick routes

Write the copy as markdown, then build and check:

| Output | Command |
| --- | --- |
| Markdown | `python3 "$HOME/.agents/skills/doc-style/check_doc.py" draft.md` |
| `.docx` or PDF | `python3 "$HOME/.agents/skills/doc-style/build_docx.py" draft.md out.docx` (Route D) |
| Google Doc | Build `.docx`, upload converted, check export (Route A). Existing Doc: Route C |
| HTML / Artifact | `python3 "$HOME/.agents/skills/doc-style/build_html.py" draft.md out.html [--fragment]` (Route E; zero-dep) |
| External editor | Steps 1-3, then `check_doc.py draft.md` before pasting |

Verify the output:
```bash
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --original before.md
```
Exit code 1 means at least one error. `build_docx.py` and `check_doc.py` rerun themselves under `uv` when `python-docx` is missing; `build_html.py` runs directly with stdlib Python.

When modifying scripts, run `python3 "$HOME/.agents/skills/doc-style/tests/run_tests.py"`. Do not silently edit `corrections.md` inside the skill repo during normal document tasks; mention any new recurring pattern in your handoff instead.
