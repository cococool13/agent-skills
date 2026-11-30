# Routes: HTML, slides, and other outputs

## Route E: HTML page or Artifact

Use for a web page, an Artifact, or a quick PDF without LibreOffice. `build_html.py` uses pure Python (`md_parser.py`) with zero third-party dependencies.

1. Build the page:
   ```bash
   python3 "$HOME/.agents/skills/doc-style/build_html.py" draft.md out.html
   ```
   Pass `--fragment` to output only the font link, `<style>`, and `<article>` for embedding into an existing page or Artifact.
2. Check it:
   ```bash
   python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.html
   ```
   Copy rules run on the page text; style rules inspect inline `<style>` and `style=""` for fonts, colours, fills, table grids, alignment, and oxblood off links.
3. Print to PDF from Chrome (Letter, 1.25 in side margins):
   ```bash
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer --print-to-pdf=out.pdf file:///path/out.html
   ```

The page loads EB Garamond from Google Fonts (requires network unless installed locally).

## Other outputs

The cut and plain-copy passes apply to everything. Only the visual spec changes.

### Slides and one-pagers
- Same family and palette: EB Garamond, black text, oxblood on links only. No fills, gradients, or stock icons.
- One claim per slide as a full-sentence headline ("Schools in 39 states now restrict phones", not "Market overview").
- Under 40 words a slide, apart from tables. Put extra prose in speaker notes.
- A one-pager is a Title, one paragraph, at most one table, and a short list.
- Keep sentence-case headings, curly quotes, and en dashes.

### Email and long chat handoffs
- For short emails and DMs, use `human-writing`.
- No headings, bold lead-ins, or tables. Plain paragraphs and a short list at most.
- Lead with the ask or answer in line one, with the deadline in the same sentence.
- Use straight quotes and no em dashes on plain-text surfaces.
- If a message needs more than ~200 words, put the body in a document and send two lines with the link.

## Regression tests and render proof

- Run `python3 "$HOME/.agents/skills/doc-style/tests/run_tests.py" -v` after changing any script.
- Run `sh "$HOME/.agents/skills/doc-style/tests/proof/render_proof.sh" /path/to/06-long-read-eb-garamond.png` after changing a number in the visual spec (requires LibreOffice, Chrome, poppler, ImageMagick, and the mockup PNG/HTML).

## Corrections

Read `../corrections.md` for past mistakes not to repeat. Do **not** silently edit `corrections.md` inside the skill repo during ordinary document work; note any recurring rule gap in your handoff and update `corrections.md` / `tests/cases.json` only when explicitly updating the skill.

## Sources

- Wikipedia: Signs of AI writing (vocabulary, structure, formatting tells).
- `avoid-ai-writing` on GitHub (tiered word lists, technical exceptions, change summary).
- Butterick's Practical Typography (line length, margins, hyphens/dashes, curly quotes, non-breaking spaces).
