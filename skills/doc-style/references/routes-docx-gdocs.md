# Routes: .docx, PDF, and Google Docs

## Route A: new Google Doc (preferred)

1. Write the copy and finish the cut pass as markdown.
2. Build the `.docx`:
   ```bash
   python3 "$HOME/.agents/skills/doc-style/build_docx.py" draft.md out.docx
   ```
   Syntax: `#` title, `##` heading, `###` subheading, `-` bullets, `1.` numbered steps, `|` tables, `>` quote, `[text](url)` links. A single newline joins lines; two trailing spaces or `\` makes a line break.
3. Check the build:
   ```bash
   python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --original draft-before.md
   ```
   Fix errors and rebuild.
4. Upload as a native Google Doc with `UploadFile` (`convertToGoogleFormat: true`). Google preserves Title, Heading 1-3, Normal, list, and table formatting.
5. Download back as `.docx` (`DownloadFile`) and run `check_doc.py` on that export. Google's export is what the reader gets.

Why not build in Docs directly: Docs API tools cannot set paragraph spacing, table borders, cell padding, or named style definitions. Importing a styled `.docx` avoids all of that.

## Route B: the template doc

A private Doc named "Long Read template" in the Drive folder "Doc Style" holds every style, a list, and a table. Its side margins are still 1 inch; set them to 1.375 inches by hand (File -> Page setup) or use Route A.

1. `copy_file` (Drive) with the template `fileId`, `title`, and `parentId`.
2. `read_document` (Docs) on the copy to get indexes.
3. `delete_content` for the sample body, then `insert_text`, `apply_paragraph_style`, `create_list`, `insert_table`, and `set_table_column_width`. Re-read between writes because every write shifts indexes.
4. On HTTP 429 (shared Docs write quota), wait a minute and retry the same call.

## Route C: restyle an existing document

1. Read it (`read_document` or `DownloadFile` as `.docx`), then run `check_doc.py before.docx`. Never edit a shared Doc in place to experiment; work on an export or copy.
2. Run the cut and plain-copy passes on the text, keeping a copy of the original.
3. Rebuild via Route A from the cut text (faster and cleaner than editing in place).
4. If it must be edited in place (shared doc, comments, fixed URL): use `replace_text`/`delete_content`, `apply_paragraph_style`, `apply_text_style` (IBM Plex Serif, `#181715`, clear stray bold, `#FFFFFF` background), `set_paragraph_format` (`START`, `lineSpacing` 115), `set_table_cell_shading` (`#FFFFFF`). Tell the user that table borders and cell padding require Route A.
5. Re-run `check_doc.py` on a fresh export.

## Route D: .docx and PDF

- **`.docx`**: `build_docx.py` output is the deliverable. It embeds `IBM Plex Serif`, `IBM Plex Sans`, and `JetBrains Mono` inside `word/fonts/*.odttf` (ISO/IEC 29500-2 §14.2.1) so Word and LibreOffice render the exact faces without local installation. Pass `--no-embed` only if file size matters more than offline portability.
- **PDF**: convert `.docx` with LibreOffice, export PDF from Google Docs, or print the Route E HTML page from Chrome (`--local-fonts` for offline deterministic rendering).
  - On macOS, headless LibreOffice can convert `.docx` directly; check embedded fonts with `pdffonts out.pdf` to confirm `IBMPlexSerif`, `IBMPlexSans`, and `JetBrainsMono` (zero fallback to Liberation/DejaVu/Arial).
- Customer-branded templates are a brand exception (`check_doc.py --brand`).

## Checker options (`check_doc.py`)

Exit code 1 means at least one error. Scripts rerun themselves under `uv` if `python-docx`/`lxml` are missing.

```bash
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --json
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --original before.docx
python3 "$HOME/.agents/skills/doc-style/check_doc.py" draft.md --candidates
python3 "$HOME/.agents/skills/doc-style/check_doc.py" page.html
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --type reference
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --brand
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --allow-word unlock
python3 "$HOME/.agents/skills/doc-style/check_doc.py" out.docx --copy-skip-tables
```

- **Errors**: non-spec or theme font (only `IBM Plex Serif`, `IBM Plex Sans`, `JetBrains Mono`), body != 11.5 pt, oxblood off links, off-palette colours, WCAG contrast < 4.5:1, fills/highlights, numbered headings, >3 heading levels, eyebrow labels, empty paragraphs, bold lead-ins, emoji, >2 em dashes/1000 words, rules, nested bullets, gridded tables, banned words/phrases, exclamation marks, subtitles/taglines, top meta/status lines, section intros, 3+ straight quotes, raw URLs, headings >2x budget.
- **Warnings**: literal-sense words, stock clusters, filler transitions/hedges, weak leads, restated headings, headings over budget, Title Case, long sentences/paragraphs, flat rhythm, repeats, vague paragraphs, noun chains, long/bare lists, semicolons, label lines, thin sections, triads, high bold density, hyphen ranges, spaced hyphens, three dots, normal space before unit, generic link labels, unaligned numbers, missing page number, running header, cover/TOC, missing/long title, measure, cut ratio, dropped figures, margins, centred/justified text, off-scale headings, external stylesheet.
