---
name: doc-style
description: "Format, cut, and check readable documents (briefs, reports, memos, .docx, PDF, Google Docs, HTML) in Long Read v2 style. Not for code, chat, or short emails (human-writing)."
---
# Doc style (Long Read v2)

Every document goes through five steps, in this order. A document that still looks machine-made after styling skipped the first two.

1. **Cut.** Delete what the reader does not need and keep every fact: 30 to 50 percent of a padded narrative, 10 to 30 of a fact-dense reference.
2. **Write plain.** Replace stock phrases with specific sentences — stock phrases signal boilerplate and make readers skim past real facts.
3. **Structure.** Max one heading per 2–4 paragraphs (no single-sentence orphan sections), informative claim headings (verify with `check_doc.py --outline`), one idea per paragraph, tables only for tabular data.
4. **Style.** Build from `spec.json` (`--preset long-read|brief|spec`): IBM Plex Serif body, IBM Plex Sans headings/tables/footer, JetBrains Mono code, `#141414` ink, oxblood `#7B2D26` on links only, hairline tables with min-token widths and `tblHeader`/`cantSplit`/`widowControl`, no fills, and OOXML-embedded TTFs in `.docx`.
5. **Ship & Verify.** Run `doc_ship.py` (or `check_doc.py`) to verify zero errors, `pdffonts` zero-fallback, page-budget / widow-page QA, and WCAG 2.2 SC 1.4.12 text-spacing overflow before handing over.

## References to load
- Always read [references/cut-and-copy.md](references/cut-and-copy.md) and [corrections.md](corrections.md) first.
- Load only the route file for your target format:
  - `.docx`, PDF, or Google Doc -> [references/routes-docx-gdocs.md](references/routes-docx-gdocs.md)
  - HTML page, Artifact, slides, or one-pager -> [references/routes-html-other.md](references/routes-html-other.md)
  - Manual styling, evidence table, or builder edits -> [references/visual-spec.md](references/visual-spec.md)

## Quick routes

| Output | Command |
| --- | --- |
| Auto-fix draft | `python3 "$HOME/.agents/skills/doc-style/check_doc.py" draft.md --fix --out draft.md` |
| Layer-cake outline | `python3 "$HOME/.agents/skills/doc-style/check_doc.py" draft.md --outline` |
| Full ship + QA | `python3 "$HOME/.agents/skills/doc-style/doc_ship.py" draft.md --out-dir ./dist [--preset long-read\|brief\|spec] [--self-contained] [--gdocs]` |
| `.docx` only | `python3 "$HOME/.agents/skills/doc-style/build_docx.py" draft.md out.docx [--preset long-read\|brief\|spec]` |
| HTML / Artifact | `python3 "$HOME/.agents/skills/doc-style/build_html.py" draft.md out.html [--preset ...] [--self-contained] [--fragment]` (zero-dep) |
| Check any file | `python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx [--preset ...] [--original before.md]` |

Exit code 1 means at least one error. `build_docx.py`, `check_doc.py`, and `doc_ship.py` rerun under `uv` when `python-docx`/`lxml` are missing; `build_html.py` runs directly with stdlib Python.

When modifying scripts, run `python3 "$HOME/.agents/skills/doc-style/tests/run_tests.py"`. Do not silently edit `corrections.md` inside the skill repo during normal document tasks; mention any new recurring pattern in your handoff instead.
