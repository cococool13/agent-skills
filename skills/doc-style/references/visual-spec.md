# Visual spec (Long Read v2)

`spec.json` is the single source of truth for `build_docx.py`, `build_html.py`, `check_doc.py`, and `tests/run_tests.py`. Zero typographic constants are duplicated in Python.

## Font roles & binary-measured traits

All metrics below were measured directly from the static `.ttf` binaries (`OS/2`, `hhea`, `hmtx`, and rasterized glyph disambiguation) across a 38-font audit of openly licensed Google Fonts verified to render natively in Google Docs.

| Role | Family (OFL 1.1) | System fallback | x-height (`sxHeight/UPM`) | Natural LH (`hhea`) | `I/l` dist. | Zero core ink | Default tabular digits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Body, lists, quotes | **IBM Plex Serif** | Georgia, Times New Roman, serif | `0.516` | `1.300` | `0.07` | `0.000` (clean) | Yes |
| Title, H1–H3, tables, footer | **IBM Plex Sans** | -apple-system, Segoe UI, Helvetica, sans-serif | `0.516` | `1.300` | `0.35` | `0.000` (clean) | Yes |
| Inline & fenced code | **JetBrains Mono** | ui-monospace, SFMono-Regular, Menlo, monospace | `0.550` | `1.320` | `0.31` | `0.456` (dotted) | Yes |

## Type scale & layout (`spec.json`)

| Element | Font role | Size (pt) | Weight / Style | Color (contrast) | Leading (em) | Space before / after (pt) | Word/Docs multiple |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Title (`#`) | Heading | 28.0 | 700 upright | `#141414` (18.42:1) | 1.15 | 0 / 14 | `0.885` |
| Heading 1 (`##`) | Heading | 18.0 | 700 upright | `#141414` (18.42:1) | 1.20 | 26 / 7 | `0.923` |
| Heading 2 (`###`) | Heading | 14.5 | 700 upright | `#141414` (18.42:1) | 1.25 | 20 / 5 | `0.962` |
| Heading 3 (`####`) | Heading | 12.0 | 700 upright | `#58554F` (7.43:1) | 1.30 | 14 / 4 | `1.000` |
| Body (`Normal`) | Body | 11.5 | 400 upright | `#141414` (18.42:1) | 1.50 | 0 / 10 | `1.154` |
| Lists | Body | 11.5 | 400 upright | `#141414` (18.42:1) | 1.50 | 0 / 4 (14 last) | `1.154` |
| Quote | Body | 11.5 | 400 italic | `#141414` (18.42:1) | 1.50 | 14 / 10 (`1.5 pt` ink left rule) | `1.154` |
| Tables | Heading | 10.0 | 700 header & col 1 | `#141414` (18.42:1) | 1.35 | 8 / 18 (`0.75 pt` outer, `0.5 pt` inner `#D8D8D4`) | `1.038` |
| Code | Mono | 9.5 | 400 upright | `#141414` (18.42:1) | 1.45 | 12 / 12 (`1.5 pt` `#D8D8D4` left rule, no ligatures) | `1.098` |
| Footer (>=1,500 words) | Heading | 9.5 | 400 upright | `#58554F` (7.43:1) | 1.30 | Right-aligned page number | `1.000` |

## Decision table & evidence sources

| Decision | Value | Evidence / Source |
| --- | --- | --- |
| Body x-height (`0.516`, `5.93 pt` at `11.5 pt`) | +18.7% larger x-height than v1 EB Garamond (`0.400`, `5.00 pt` at `12.5 pt`) | [Legge & Bigelow (2011), PMC3428264](https://pmc.ncbi.nlm.nih.gov/articles/PMC3428264/): reading speed holds above critical print size (`~0.2°` x-height); x-height, not point size, governs legibility. |
| Serif body + sans headings/tables | IBM Plex Serif + IBM Plex Sans (matched `0.516` x-height & `1.300` natural LH) | [Poole (2008)](https://alexpoole.info/blog/which-are-more-legible-serif-or-sans-serif-typefaces/): no consistent serif vs. sans winner—judge x-height, counters, and spacing. [NN/G](https://www.nngroup.com/articles/layer-cake-pattern-scanning/): visually distinct headings support layer-cake scanning. |
| Exclude dyslexia-specific fonts | No OpenDyslexic / Dyslexie | [Kuster et al. (2017), PMC5629233](https://pmc.ncbi.nlm.nih.gov/articles/PMC5629233/): specialized dyslexia fonts produce no reading speed or accuracy gain. |
| Choose on measurable traits, not preference | 38-font binary audit (`audit_fonts.py`) | [Wallace et al. (2022), ACM TOCHI](https://dl.acm.org/doi/10.1145/3502222): readers vary widely by font (~35% speed swing) and subjective preference rarely predicts fastest font (~18%). |
| Reject Atkinson Hyperlegible in prose/tables | `0.000` zero core ink in IBM Plex vs. `0.467` slashed zero in Atkinson Next | Binary raster audit (`audit_fonts.py`): slashed zeros in prose numbers (`2026`, `$40,000`) read like serial codes; reserved for `JetBrains Mono` code (`0.456` dotted zero). |
| Measure & side margins | `1.375 in` left/right (`5.75 in` column, `~77.7` CPL at `11.5 pt`) | [Butterick, Line Length](https://practicaltypography.com/line-length.html): 45–90 CPL target (v1 EB Garamond ran ~92.5 CPL at 12.5 pt). |
| Body leading (`1.50 em`) | `17.25 pt` baseline-to-baseline (`1.154` multiple in Word/Docs) | [WCAG 2.2 SC 1.4.12](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing) (`>=1.5×` floor) + [Butterick, Line Spacing](https://practicaltypography.com/line-spacing.html) (120–145% print baseline; large x-height benefits from `1.5×`). |
| Palette & contrast | `#141414` (18.42:1), `#58554F` (7.43:1), `#7B2D26` links only (9.35:1) | [WCAG 2.2 SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum): `>=4.5:1` AA minimum (`>=7:1` AAA); all three exceed AAA. |
| Heading spacing asymmetry | Above/below ratio `3.5:1`–`4.0:1` (`26/7`, `20/5`, `14/4 pt`), one-sided gaps | [NN/G](https://www.nngroup.com/articles/layer-cake-pattern-scanning/) + Gestalt proximity (visual grouping of heading with its section); one-sided gaps reconcile Docs vs. Word/CSS collapsing. |
| Modular type scale ratio (`~1.25`) | Title 28, H1 18, H2 14.5, H3 12, Body 11.5 | **Heuristic (no study)**: no controlled study proves a specific modular ratio; chosen for clear step separation at a glance without wrapping H1 onto three lines. |
| Zero background fills / hairline tables | `0.75 pt` ink outer, `0.5 pt` `#D8D8D4` inner, no vertical rules, no fills | **Heuristic (no study)**: house editorial restraint inherited from Long Read v1. |
| Embedded TTFs in `.docx` | ISO/IEC 29500-2 §14.2.1 obfuscated `.odttf` in `word/fonts/` | Engineering requirement for portable Word/LibreOffice rendering when fonts are not locally installed. |
