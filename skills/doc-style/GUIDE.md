# Doc style

Every document goes through five steps in this order. Skipping the first two is the usual reason a document still looks machine-made after it has been styled.

1. Cut. Delete everything the reader does not need, never a fact.
2. Write plain. Replace stock phrases with specific sentences.
3. Structure. Few headings, one idea per paragraph, tables only for tabular data.
4. Style. Apply the visual spec through the builder, the template or the restyle pass.
5. Check. Run `check_doc.py` on the exported file and fix every error.

Read `corrections.md` before starting. It holds mistakes already corrected once. Do not repeat them. After the five steps, do the read-aloud pass in section 7 and write the change list in section 8.

## 1. Cut

Cut the finished draft before any styling. The goal is fewer words and every fact kept. The checker measures both: the cut ratio, and a "figures dropped" line that lists every number in the original missing from the new version.

### Decide the document type first

The type sets the target. Decide it before you cut, and say it in the change list.

- Narrative: explains, argues or tells. Briefs, memos, proposals, plans, handoff guides, letters. Target a 30 to 50 percent cut.
- Reference: mostly facts, figures, citations, steps and tables. Pitch stats, logistics sheets, specifications, price lists, research briefs with links. Target a 10 to 30 percent cut.

The checker decides automatically (`--type auto`): reference when the text has 15 or more digit characters per 100 words, 5 or more links per 500 words, list items for 40 percent or more of the paragraphs (a procedure), tables holding 30 percent of the words, or six tables. Override with `--type narrative` or `--type reference` when it guesses wrong.

The rule behind the split: cut text, not facts. A stress test on eight real documents (a business plan, a handoff guide, 23 outreach emails, pitch stats, a setup log, a research brief, an event master document and a logistics sheet) found every one fact-dense. A careful cut took 5 to 39 percent of their words, median 15, before the next cut would have removed a fact. The 30 to 50 percent target comes from padded first drafts, where it is hit routinely. Forcing it on a document that is already facts deletes data, and cutting a padded narrative by 10 percent leaves the padding.

### The ladder

For each element, ask in order:

1. Should this exist? If the heading or the first sentence already says it, delete it.
2. Does the label need to exist? A reader who sees the content does not need a name for it.
3. Is it there to pre-empt a worry or to sound careful? Delete it.
4. Would the reader miss it? Read each paragraph as the reader. If nothing they do or decide would change without it, delete it. Delete rather than shorten.

### Measurable limits

The checker enforces these, so write to them.

- Lead sentence. The first sentence of every paragraph states the claim. Read only the first sentences and you should have the argument. Do not open with a question, with So, And, But or Also, with Here or Below, or with "As mentioned". The checker warns on each.
- Heading budget. At most 3 headings per 500 words in a narrative, 5 in a reference, and four headings are always allowed. Twice the budget is an error. A section under 30 words merges into its neighbour. A heading's first sentence must add something, never restate the heading.
- Sentences. Average 12 to 20 words, warning above 22. No sentence over 40 words. Three or more over 40, or one over 55, is a warning. If 85 percent of the sentences fall between 8 and 20 words the rhythm is flat: add a very short one and a longer one.
- Paragraphs. Five sentences or 120 words at most. One idea each.
- List items. At most 45 words each. A list of bare phrases (four or fewer words, no numbers) is a warning. Write sentences or delete the list.
- Repeats. A sentence that says what an earlier sentence said goes, and so does a second mention of the same fact (the checker flags sentences with 70 percent word overlap).
- Specifics. Paragraphs of 25 or more words with no number, name or date are flagged as vague. Add the specific or cut the paragraph.

### Delete outright

- Taglines, subtitles, and any italic or grey line under a title or heading.
- Status, "prepared for" and "draft for" lines the file name or the sender already gives. A date the reader needs goes in the first sentence.
- Intro and helper text such as "this section covers", "below is" and "as mentioned".
- Recaps and closers: summary and conclusion paragraphs, "next steps" that repeat the body, a final paragraph that restates the first.
- Subheadings that restate the heading or name a single paragraph.
- Labels and bold lead-ins ("Why this matters:", "Note:") in front of a sentence. Write the sentence.
- Filler adverbs and hedges, unless the uncertainty is a fact the reader needs. If it is, say what is uncertain and why, once.
- Quoted restatements of an instruction already summarised in the text.
- Duplicate rows and columns in tables that repeat a fact.
- Timestamped log entries in a handoff or status document. Collapse them to the current state and keep the one date that matters. A reader needs where things stand, not the history of getting there.
- Cross-references that depend on numbering. The builder strips heading numbers, so "see section 3" breaks. Name the heading instead.

Merge any section under about 30 words into its neighbour. Fold a one-row or two-row key-value table into a sentence. Put the updated-at stamp of a living document in its last line, never at the top.

Never lose a fact. Numbers, dates, names, sources, decisions, deadlines and caveats that change what the reader does all stay. If a cut removes something a reader might want back, such as a quote or a source, list it in the change list.

Use `python3 check_doc.py draft.md --candidates` to list the paragraphs most worth cutting, with the reason for each. Treat it as a starting list, not a verdict.

## 2. Plain copy

Write like a person who knows the subject and is short of time.

- Plain verbs: use, build, show, send, start.
- Concrete numbers, names and dates in place of adjectives. "Cut load time from 4.1 s to 1.2 s" rather than "significantly improved performance".
- One claim per sentence, active voice, subject first. Use a plain "is" or "has" where a fancier verb for being or having is on offer.
- Lead with the answer, then the reason.
- Vary sentence length. Avoid three sentences of the same shape in a row.
- One term per thing. Do not rotate synonyms to avoid repetition. This is the tell people call elegant variation, and it makes a document harder to follow.
- No contrasts that deny one thing to announce another. No runs of exactly three adjectives or reasons unless there are exactly three.
- No exclamation marks, no emoji, no rhetorical questions as openers, no chatbot courtesy lines (praise for the question, an offer of more help).
- No trailing participle phrases that add a significance claim. End the sentence.
- No vague authorities: an unnamed expert, study or industry report. Name the source or cut the claim.
- No outline-style endings that list obstacles and a hopeful outlook. A document ends on its last fact or request.
- Em dashes: at most 2 per 1,000 words, none in headings. A comma or a period almost always does the job.
- Semicolons are rare. Use a period.
- Sentence-case headings. Title Case headings are a tell.
- Few abstract nouns. Words ending in -tion, -ment and -ity pile up into noun chains. The checker warns when they pass 6 percent of the words.

Fix the content, not the tells. When a draft reads machine-made, the cause is generic content: specifics were replaced by safe positives. Swapping a flagged word for a synonym leaves the sentence empty and often makes it worse. Put the number, the name or the decision back, or delete the sentence.

### Word lists

The checker holds three tiers, listed in `wordlist.txt` (regenerate it with `python3 check_doc.py --list-words`).

- Errors: words with no literal use in ordinary documents, plus stock phrases and structures.
- Warnings that allow a literal sense: a few words are fine when the meaning is literal, such as a phone that is unlocked or privileges that are elevated. Pass `--allow-word unlock` to silence one after you have checked.
- Cluster warnings: words that are fine alone and a tell when four or more turn up together.

Word lists age. Models change and so do their favourite words, which is why the list leans on structure (significance claims, vague attribution, trailing participles, filler transitions) as much as on vocabulary. Add words in `check_doc.py` when you see a new pattern. Do not rely on AI-text detectors, which are unreliable, or on a hunch that you can spot machine text. People score near chance at it. Rely on the measurable rubric above.

## 3. Structure and format

A premium document is quiet. The reader should see text, not furniture.

- Title, then the first paragraph. No subtitle, no byline block, no status line, no cover page, no table of contents under 6,000 words (Docs shows an outline already).
- A title is a plain noun phrase under 10 words, with no period.
- At most two heading levels for most documents, three as a hard limit. A heading is a noun phrase or a plain statement of 2 to 6 words in sentence case, with no numbering, colon, emoji, all caps or em dash.
- A heading needs at least two paragraphs or a table under it. Otherwise merge it up.
- One idea per paragraph, 2 to 5 sentences. Break a paragraph when the idea changes.
- Lists for three to six parallel, full-sentence items, one level only, no bold lead-in. Do not turn a paragraph into bullets to look organised. Use a numbered list only for steps in order.
- Tables only for data with rows and columns to compare. Prose in cells means the content is not tabular. Never use a one-cell table as a callout box. Right-align a column that holds only numbers.
- At most one pull quote per document, as an indented quote paragraph with a thin left rule and no fill.
- No empty paragraphs for spacing, no horizontal rules, no page breaks except before an appendix, no icons, badges or callout boxes.
- Bold: a phrase or two in the whole document at most. Italic for table headers, minor headings, titles of works and a term on first use.
- Links read as words. Write the descriptive label ("Stripe dashboard"), never a raw URL, and never "here" or "click here". If you only have a URL, use its domain as the label. The checker errors on a raw URL and warns on a generic label.
- Sources go in the sentence or a table column in short form: "Stripe dashboard, Nov 15, 2026".
- Acronyms: spell out at first use unless the reader uses it daily.

### Brand exception

A document that must keep another organisation's look (a logo, a brand colour, a template) is out of scope for the visual spec. Still run the cut and the plain-copy passes on it, then check it with `check_doc.py --brand`, which skips the font, colour, fill, table-grid, margin and page-number rules. Do not restyle it.

### Dense documents

A logistics sheet or a pitch-stats page is fine at 4 headings and 5 tables. Keep the cuts to text. Prefer a table over a list when each item has two or more attributes. Merge headings that hold under 30 words.

## 4. Visual spec

The spec as data. It is the source for `build_docx.py`, the template and `check_doc.py`.

```yaml
font: EB Garamond          # one family everywhere, Google Fonts, listed in the Docs font picker under "More fonts"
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

Leading is in em, as in CSS. Word and Docs set line spacing as a multiple of the font's natural line height, which is 1.305 em for EB Garamond, so the multiple is the leading divided by 1.305: 1.073 for body, 0.843 for the title, 0.92 for headings and 1.034 for table cells. In Docs, type 1.07 for body text. Heading weight is 700 because 600 cannot be set through Docs tools or a .docx import.

Gaps are one-sided because renderers disagree about two spaced paragraphs in a row: CSS, Word and LibreOffice take the larger of the two spaces, and Docs is believed to add them (not measured). With 0 below the upper paragraph both readings give the same gap.

### Why these numbers

The side margins went from 1 inch to 1.25 inches after measuring a render: at 1 inch the line ran about 92 characters, and the longest reached 108. Matthew Butterick's guidance is 45 to 90 characters a line and that "one inch is not enough" for 12 pt text, which he sets at 1.5 to 2 inches. 1.25 inches gives a 6.0 inch column of about 85 characters, close to the top of the range while staying printable on Letter. The checker estimates the measure from the page width, the margins and the Normal size, and warns outside 55 to 92.

### Typography the builder handles

`build_docx.py` applies these by default (turn them off with `--no-smart`), and the checker looks for each one in a file made another way.

- Curly quotes and apostrophes. Straight marks are an error in a typeset document: three or more, and the checker errors.
- En dash for number ranges: 30–45 minutes, not 30-45. Never a spaced hyphen as a dash.
- The ellipsis character, never three dots.
- A non-breaking space between a number and its unit (12.5 pt, 9:00 AM, 8 GB), between a month and a day, and after Week, Section, Step, Table, Figure, No. and Version.
- No double spaces after a period.
- Right-aligned numeric table columns.
- Heading numbers stripped. `--keep-numbers` keeps them.
- Real numbered lists, so that "4." continues a list.
- Bullets set in EB Garamond, not the Symbol font Word uses by default.

Hyphens, dashes, quotes and non-breaking spaces are all from Butterick's Practical Typography (sources below).

### Title block and furniture

- The title starts the first page. No cover page, no logo block, no byline under it.
- A page number in the footer for any document of 1,500 words or more. None for shorter ones.
- No running header. No watermark.
- Hairline table rules only, no fills, 6.0 inch width, header row in italics.

## 5. Routes

### Route A: new Google Doc (preferred)

1. Write the copy and finish the cut pass on it as markdown.
2. Build the file: `python3 build_docx.py draft.md out.docx`. The syntax is at the top of the script: `#` title, `##` heading, `###` subheading, `-` bullets, `1.` numbered steps, `|` tables, `>` quote, `[text](url)` links. A single newline joins lines. Two trailing spaces or a backslash makes a line break, which is how email headers (To, Subject) stay on separate lines.
3. Run `python3 check_doc.py out.docx --original draft-before.md`. Fix errors, rebuild.
4. Upload as a native Doc with `UploadFile`: `connection` is the Google Drive connection, `sourcePath` is the .docx, `destination.folderId` or `destination.path` is the folder, `destination.name` is the title and `destination.convertToGoogleFormat` is true. Google keeps Title, Heading 1 to 3, Normal, and the list and table formatting.
5. Verify the result with `DownloadFile` (a Doc comes back as .docx with the fonts embedded) and run `check_doc.py` on that export. Google's export is what the reader gets, so it is the file to check.

Why not build in Docs directly: the Docs tools can insert text, apply named styles, set character formatting, alignment, indents and line spacing, and edit tables, but they cannot set paragraph spacing, table borders, cell padding or the definition of a named style. Importing a styled .docx avoids all of that.

### Route B: the template doc

A private Doc named "Long Read template" in the Drive folder "Doc Style" holds every style, a list and a table. Use it for a quick start or when the user wants to type into a styled doc. Its page margins are still 1 inch on every side, from before the 1.25 inch decision. Set the sides by hand (File, Page setup) or use Route A, which has them right. A re-upload of the template is proposed but not done.

1. `copy_file` (Drive) with `fileId` the template id, `title` the new name and `parentId` the folder.
2. `read_document` (Docs) on the copy to get indexes.
3. `delete_content` for the sample body, then `insert_text` for the copy, `apply_paragraph_style` with `namedStyleType` TITLE, HEADING_1, HEADING_2, HEADING_3 or NORMAL_TEXT, `create_list` for bullets, `insert_table` then `set_table_column_width` for tables. Re-read between writes, because every write shifts the indexes.
4. If the template is not at hand, use Route A.

Docs tools with the `docs_` prefix on the Drive connector do the same. If a write returns 429 (the Docs write quota is shared), wait a minute and retry the same call.

### Route C: restyle an existing document

Use when the user hands over a document that is already written.

1. Read it: `read_document` for a Google Doc, or `DownloadFile` (it returns .docx), then `python3 check_doc.py before.docx` for the list of problems. Never edit a shared Doc in place to try this. Work on an export or a copy.
2. Do the cut and plain-copy passes on the text. Keep a copy of the original.
3. Rebuild through Route A from the cut text. This is faster and more reliable than editing in place.
4. If it must be edited in place (shared doc, comments, a link that must not change): `replace_text` and `delete_content` for the copy; `apply_paragraph_style` to reset every paragraph to NORMAL_TEXT or a heading; `apply_text_style` with `fontFamily` EB Garamond, `textColor` `#141414`, `bold` false on stray bold lead-ins, and `backgroundColor` set to `#FFFFFF`; `set_paragraph_format` with `alignment` START and `lineSpacing` 110; `set_table_cell_shading` with `#FFFFFF` to clear fills. Delete empty paragraphs and rules with `delete_content`. Table borders and cell padding cannot be changed with these tools, so tell the user the borders need Route A.
5. Re-run the checker on a fresh export.

### Route D: .docx and PDF

- .docx: `build_docx.py` output is the deliverable. Keep the fonts installed or embedded: send it from a machine that has EB Garamond, or export through Google Docs, which embeds the font.
- PDF: convert the .docx with LibreOffice on a machine that has EB Garamond installed, or `export_file` with format `pdf` from the Doc, or print the Route E page from Chrome. On a Mac, headless LibreOffice does not see `~/Library/Fonts` unless fontconfig is pointed at it: `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf soffice --headless --convert-to pdf out.docx`. Without it the PDF comes out in Linux Libertine and still looks plausible, so run `pdffonts out.pdf` and confirm every font is EBGaramond. Then open the result and look at the first page and one table page for wrapping and orphaned headings.
- EB Garamond on this Mac is four static files in `~/Library/Fonts` (Regular, Bold, Italic, Bold Italic). If they are missing, the render falls back to another font and proves nothing.
- A document that has to match a customer's template is a brand case (section 3).

### Route E: HTML page

Use for a web page, an Artifact or a quick PDF without LibreOffice.

1. Build the page: `python3 build_html.py draft.md out.html`. It takes the same markdown as `build_docx.py` and shares its parser, so the two outputs wrap alike. `--fragment` writes only the font link, the style block and the article, for pasting into an existing page or an Artifact.
2. Check it: `python3 check_doc.py out.html`. The copy rules run on the page's text, and its CSS is read for fonts, colours, fills, table grids, alignment and oxblood off a link. A page written by hand or by another tool goes through the same command.
3. For a PDF, print from Chrome: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer --print-to-pdf=out.pdf file:///path/out.html`. The page's print rules give Letter with 1.25 in sides.

The page loads EB Garamond from Google Fonts, so it needs a network connection unless the font is installed.

### What the scripts need

The scripts need `python-docx` and `lxml`. When those are missing they rerun themselves under `uv`, which installs both into a cache, so `python3 build_docx.py ...` works on a machine that has only `uv`. Without `uv`, run `pip install python-docx lxml`.

## 6. Check before handing over

Run the checker on the exported file, in whichever form fits.

```
python3 check_doc.py out.docx                          # human-readable
python3 check_doc.py out.docx --json                   # for scripts
python3 check_doc.py out.docx --original before.docx   # adds the cut ratio, the target and the figures dropped
python3 check_doc.py draft.md --candidates             # markdown works too; lists paragraphs to cut
python3 check_doc.py page.html                         # an HTML page: copy rules on the text, style rules on the CSS
python3 check_doc.py out.docx --type reference         # override the auto type
python3 check_doc.py out.docx --brand                  # another organisation's look: skip style rules
python3 check_doc.py out.docx --allow-word unlock      # a banned word used literally
python3 check_doc.py out.docx --copy-skip-tables       # ignore table text, for prompt libraries and quoted material
python3 tests/run_tests.py                             # regression suite, run after changing a script
```

Exit code 1 means at least one error.

Errors: a font other than EB Garamond, or no font set at all (a theme font). Body text at a size other than 12.5 pt. Oxblood on anything but a link. Any colour outside the palette. Fills and highlights. Numbered headings. More than three heading levels. Eyebrow labels. Empty paragraphs. Bold lead-ins. Emoji. Em dashes over 2 per 1,000 words. Rules. Nested bullets. Gridded tables. Banned words and phrases. Exclamation marks. A subtitle, tagline or italic line under a heading. A meta or status line at the top. A section intro. Three or more straight quotes. A raw URL in the text. Headings over twice the budget.

Warnings: literal-sense words, stock-word clusters, filler transitions and hedges. Weak lead sentences. A heading that restates itself. Headings over budget. Title Case headings. Long sentences or paragraphs. Flat rhythm. Repeated sentences. Vague paragraphs. Noun chains. Long list items and bare lists. Semicolons. Label lines. Thin sections. Lists of three. High bold density. Hyphen ranges, spaced hyphens, three dots, a normal space before a unit. Generic link labels. Unaligned number columns. A missing page number. A running header. A cover page or contents page. A missing or long title. The line measure. A cut ratio outside the target. Figures dropped from the original. Margins. Centred or justified text. A heading size off the scale. An external stylesheet on an HTML page.

A pass is the minimum. Then open the document once and read the first screen as a stranger would. If anything looks like decoration, remove it.

## 7. Read aloud

The last pass is by ear, because rhythm and filler show up in speech first. Read each paragraph out loud, or at least subvocalise it. Wherever you stumble, run out of breath or hear yourself performing, the sentence is too long, too padded or too grand. Fix the sentence, then run the checker again. The checker catches the measurable tells and misses everything that needs a reader.

## 8. Change list and hand-off

Keep a short change list while you work, because a cut with no record cannot be reviewed:

- the document type and the target;
- words before and after, and the cut ratio from `--original`;
- what was removed, by category (intro, recap, labels, duplicates, history);
- every figure or name from the "dropped" lines that was cut on purpose;
- anything a reader might want back.

Give the link or the file and one sentence on what the document is. Do not describe the styling or list the rules followed. Include the change list only when the user asks, or when you cut a fact they may want back. Then say which in one line.

## 9. Other outputs

The cut and plain-copy passes apply to everything. Only the visual spec changes.

### Slides and one-pagers

- Use the same family and palette: EB Garamond, black text, oxblood on links only. No fills, no gradients, no stock icons.
- One claim per slide as a full-sentence headline. The body supports it with a number, a table or a quote. If the headline is a topic label ("Market overview"), rewrite it as a claim ("Schools in 39 states now restrict phones").
- Under 40 words a slide, apart from tables. Cut text from the slide and put it in the speaker notes.
- A one-pager is a Title, one paragraph, one table at most and a short list. A one-pager that needs a third heading is a document.
- Keep sentence-case headings, curly quotes and en dashes, as in a document.

### Email and long chat handoffs

- No headings, bold lead-ins or tables. Plain paragraphs and a short list at most.
- Lead with the ask or the answer in the first line, with the deadline in the same sentence.
- Use straight quotes and no em dashes. Plain-text surfaces turn curly quotes into a tell, and a hyphen or a comma does the job. This is the one place the typeset rules reverse.
- Name the file or link once with a descriptive label, never a raw URL on its own line unless the surface has no links.
- If a message needs more than about 200 words, put the body in a document and send two lines with the link.
- A chat handoff of a long document gets one sentence on what it is, then the link.

## 10. Corrections

`corrections.md` is a plain list. Each line holds the date, what was wrong and the rule that now covers it. Read it first. When the user corrects a document ("too many headings", "that colour", "cut this"), append a line the same turn and, if a script could catch the pattern, add it to `check_doc.py` and add a case to `tests/cases.json`.

## 11. Regression tests

`tests/` holds fixtures and a runner. `python3 tests/run_tests.py -v` builds each fixture and checks the verdicts. It covers the cut pairs from the stress test, a sloppy document that must fail hard, a real machine-styled .docx, a default Word file and an AI-styled HTML page that must fail the format rules, and two guard files for false positives (a literal "unlock", a checkbox glyph, email headers, a citation tag, first sentences that begin with "Draft", "From" or "Version", a year in a heading, one bold term). A case with `"via": "html"` builds the fixture with `build_html.py` and checks the page. After the cases the runner asserts what the checker cannot see from outside: the spacing, leading, bullet, table rules, margins and kerning the builder writes.

`tests/proof/` holds the render proof. `sh tests/proof/render_proof.sh` builds the mockup's content as .docx and .html, renders them with LibreOffice and Chrome, fails if any font but EB Garamond was embedded, compares the two renders line by line and the page's CSS against the mockup's, and writes `side-by-side.png`. Run it after changing a number in section 4. It needs LibreOffice, Chrome, poppler and ImageMagick. When a checker rule is wrong in either direction, add the document to `tests/fixtures/`, add a case to `tests/cases.json`, fix the rule, and run the suite.

## Sources

The method draws on these pages. Nothing here is a rule by itself. The rules above are the ones the checker enforces.

- [Wikipedia, Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing): the catalogue of vocabulary, structure and formatting tells, including copula avoidance, significance claims, vague attribution and trailing participles.
- [avoid-ai-writing on GitHub](https://github.com/conorbronsdon/avoid-ai-writing): tiered word lists (always flag, flag in clusters, flag at high density), technical-context exceptions and a change-summary step.
- Butterick's Practical Typography: [line length](https://practicaltypography.com/line-length.html), [page margins](https://practicaltypography.com/page-margins.html), [hyphens and dashes](https://practicaltypography.com/hyphens-and-dashes.html), [straight and curly quotes](https://practicaltypography.com/straight-and-curly-quotes.html), [nonbreaking spaces](https://practicaltypography.com/nonbreaking-spaces.html).
- X, on what holds up in 2026 writing: [JamesOClark](https://x.com/JamesOClark/status/2100298701642080709), [TextsightAI](https://x.com/TextsightAI/status/2107418085569565083), [TownmediaLabs](https://x.com/TownmediaLabs/status/2119974398098636992), [synopsi](https://x.com/synopsi/status/2067976938095063063), [ContentCon4821](https://x.com/ContentCon4821/status/2012138522896122181), [TorbenRobertson](https://x.com/TorbenRobertson/status/2011854934564655452), [marginmints](https://x.com/marginmints/status/2121335617397416290), [MrAInform](https://x.com/MrAInform/status/2099392718401318912), [NuScienta](https://x.com/NuScienta/status/2022045705448436064) and [big_jess07](https://x.com/big_jess07/status/2082625172733837713).
- X, on automated checks over taste: [Matt Pocock](https://x.com/mattpocockuk/status/2122316570852487441), whose point that nuance tends to lead to slop is why this skill measures instead of advising.
