---
name: doc-style
description: >-
  Use when about to write, edit, clean up or restyle a document people will
  read: brief, report, memo, proposal, guide, Google Doc, .docx, PDF, HTML page.
  Load before any docx, pdf, Docs or Artifact tool. Not code or chat.
---
# Doc style

Every document goes through five steps, in this order. A document that still looks machine-made after styling skipped the first two.

1. **Cut.** Delete what the reader does not need and keep every fact: 30 to 50 percent of a padded narrative, 10 to 30 of a fact-dense reference.
2. **Write plain.** Replace stock phrases with specific sentences.
3. **Structure.** Few headings, one idea per paragraph, tables only for tabular data.
4. **Style.** Build it in the Long Read look: EB Garamond, black text, oxblood #7B2D26 on links only, hairline tables, no fills, 1.25 in side margins.
5. **Check.** Run `check_doc.py` on the finished file and fix every error before handing it over.

Before you start, Read `GUIDE.md` in this folder (the cut rubric, the spec in section 4, the routes, the checker's rules) and `corrections.md` (mistakes already corrected once).

Write the copy as markdown, then pick the output:

| Output | How |
| --- | --- |
| Markdown | `python3 check_doc.py draft.md`: copy rules only |
| .docx or PDF | `python3 build_docx.py draft.md out.docx`, then GUIDE.md Route D |
| Google Doc | build the .docx, upload it converted, check the export: Route A. An existing Doc: Route C |
| HTML page or Artifact | `python3 build_html.py draft.md out.html [--fragment]`: Route E |
| Claude Doc or another editor with its own look | steps 1 to 3, then `python3 check_doc.py draft.md` before pasting the copy in |

Then `python3 check_doc.py out.docx|out.html [--original before.md]`. It exits 1 on any error. Options are in GUIDE.md section 6.

The scripts rerun themselves under `uv` when `python-docx` is missing. After changing a script run `python3 tests/run_tests.py`, and after changing a number in the spec run `sh tests/proof/render_proof.sh`.

When the user corrects a document, append a line to `corrections.md` the same turn. If a script could catch the pattern, add the rule and a case in `tests/cases.json`.
