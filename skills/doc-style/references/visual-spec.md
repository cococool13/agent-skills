# Visual spec (Long Read)

The spec as data. It is the source for `build_docx.py`, `build_html.py`, the template, and `check_doc.py`.

```yaml
font: EB Garamond          # one family everywhere, Google Fonts, listed in Docs under "More fonts"
page: {size: Letter, margin_in: {top: 1, bottom: 1, left: 1.25, right: 1.25}, background: white}
measure: about 85 characters a line at 12.5 pt (6.0 in column); acceptable 65 to 90
colors: {ink: "#141414", grey: "#58554F", hairline: "#D8D8D4", accent: "#7B2D26"}   # accent = links only
accent_use: links only      # no coloured headings, no fills, no highlights, no gradients
styles:                     # size pt, weight, style, gap above pt, space after pt, leading em
  Normal:      {size: 12.5, weight: 400, italic: false, before: 0,  after: 10, leading: 1.4}
  Title:       {size: 34,   weight: 400, italic: false, before: 0,  after: 12, leading: 1.1}
  Heading 1:   {size: 20,   weight: 700, italic: false, before: 28, after: 8,  leading: 1.2}
  Heading 2:   {size: 15,   weight: 700, italic: false, before: 20, after: 6,  leading: 1.2}
  Heading 3:   {size: 13,   weight: 400, italic: true,  before: 16, after: 4,  leading: 1.2}
  List Bullet: {size: 12.5, indent_pt: 20, hanging_pt: 15, after: 4, after_last: 14, marker: "round, EB Garamond, ink"}
  List Number: {size: 12.5, indent_pt: 22, hanging_pt: 16, after: 4, after_last: 14, marker: decimal}
  Quote:       {size: 12.5, italic: true, before: 14, after: 10, left_rule_pt: 1.5, rule_color: ink, indent_pt: 14}
gaps: one-sided             # a paragraph above a block that has a gap gets 0 after, so the gap is the block's "before" alone
kerning: on                 # pair kerning, so lines break as they do in a browser
alignment: left             # never centred, never justified
footer: page number, right-aligned, 10 pt grey, only when the document is 1,500 words or more
header: none
tables:
  width_in: 6.0
  rules: {top: "0.75pt ink", bottom: "0.75pt ink", between_rows: "0.5pt hairline", vertical: none}
  fill: none
  header: {italic: true, weight: 400}
  first_column: {weight: 700}
  size_pt: 12
  leading: {header: 1.4, body: 1.35}
  cell_padding_pt: {top: 7, bottom: 7, right: 14, left: 0}   # header cells 12 right
  first_column_width: 22 percent in a two-column label and value table
  space_after_pt: 18
  numbers: right-aligned when a column is all numbers
links: {color: accent, underline: single}
list: {max_depth: 1, max_items: 6}
```

Leading is in em, as in CSS. Word and Docs set line spacing as a multiple of EB Garamond's natural line height (1.305 em), so the multiple is leading / 1.305: 1.073 for body, 0.843 for Title, 0.92 for headings, 1.034 for table cells. In Docs, type 1.07 for body text. Heading weight is 700 because 600 cannot be set through Docs tools or a `.docx` import.

Gaps are one-sided because renderers disagree about two spaced paragraphs in a row (CSS/Word/LibreOffice collapse; Docs adds). With 0 below the upper paragraph, both readings match.

## Why these numbers

Side margins are 1.25 inches (6.0 inch column, ~85 characters at 12.5 pt), keeping line measure inside Butterick's 45-90 character range while printing cleanly on Letter. The checker warns outside 55 to 92.

## Typography the builders handle

`build_docx.py` and `build_html.py` apply these by default (`--no-smart` disables them), and `check_doc.py` verifies them:

- Curly quotes and apostrophes (3+ straight marks is an error in a typeset doc).
- En dash for number ranges (`30–45`, not `30-45`). Never a spaced hyphen as a dash.
- Ellipsis character (`…`), never three dots.
- Non-breaking space between a number and its unit (`12.5 pt`, `9:00 AM`, `8 GB`), between a month and a day, and after `Week`, `Section`, `Step`, `Table`, `Figure`, `No.`, `Version`.
- No double spaces after a period.
- Right-aligned numeric table columns.
- Heading numbers stripped (`--keep-numbers` preserves them).
- Real numbered lists and EB Garamond bullets (not Symbol).

## Title block and furniture

- Title starts the first page. No cover page, no logo block, no byline under it.
- Page number in the footer only for documents of 1,500+ words.
- No running header, no watermark.
- Hairline table rules only, no fills, 6.0 inch width, italic header row.
