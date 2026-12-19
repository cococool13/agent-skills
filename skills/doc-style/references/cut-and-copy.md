# Cut, plain copy, and structure

## 1. Cut

Cut the finished draft before any styling. The goal is fewer words and every fact kept. The checker measures both: the cut ratio, and a "figures dropped" line that lists every number in the original missing from the new version.

### Decide the document type first

The type sets the target. Decide it before you cut, and say it in the change list.

- Narrative: explains, argues or tells. Briefs, memos, proposals, plans, handoff guides, letters. Target a 30 to 50 percent cut.
- Reference: mostly facts, figures, citations, steps and tables. Pitch stats, logistics sheets, specifications, price lists, research briefs with links. Target a 10 to 30 percent cut.

The checker decides automatically (`--type auto`): reference when the text has 15 or more digit characters per 100 words, 5 or more links per 500 words, list items for 40 percent or more of the paragraphs (a procedure), tables holding 30 percent of the words, or six tables. Override with `--type narrative` or `--type reference` when it guesses wrong.

The rule behind the split: cut text, not facts. A stress test on eight real documents found every one fact-dense (median cut 15 percent before facts were lost), while padded first drafts routinely hit 30 to 50 percent.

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
- Timestamped log entries in a handoff or status document. Collapse them to the current state and keep the one date that matters.
- Cross-references that depend on numbering. The builder strips heading numbers, so "see section 3" breaks. Name the heading instead.

Merge any section under about 30 words into its neighbour. Fold a one-row or two-row key-value table into a sentence. Put the updated-at stamp of a living document in its last line, never at the top.

Never lose a fact. Numbers, dates, names, sources, decisions, deadlines and caveats that change what the reader does all stay. If a cut removes something a reader might want back, such as a quote or a source, list it in the change list.

Use `python3 "$HOME/.agents/skills/doc-style/check_doc.py" draft.md --candidates` to list the paragraphs most worth cutting, with the reason for each. Treat it as a starting list, not a verdict.

## 2. Plain copy

Write like a person who knows the subject and is short of time.

- Plain verbs: use, build, show, send, start.
- Concrete numbers, names and dates in place of adjectives. "Cut load time from 4.1 s to 1.2 s" rather than "significantly improved performance".
- One claim per sentence, active voice, subject first. Use a plain "is" or "has" where a fancier verb for being or having is on offer.
- Lead with the answer, then the reason.
- Vary sentence length. Avoid three sentences of the same shape in a row.
- One term per thing. Do not rotate synonyms to avoid repetition.
- No contrasts that deny one thing to announce another. No runs of exactly three adjectives or reasons unless there are exactly three.
- No exclamation marks, no emoji, no rhetorical questions as openers, no chatbot courtesy lines.
- No trailing participle phrases that add a significance claim. End the sentence.
- No vague authorities: an unnamed expert, study or industry report. Name the source or cut the claim.
- No outline-style endings that list obstacles and a hopeful outlook. A document ends on its last fact or request.
- Em dashes: at most 2 per 1,000 words, none in headings. A comma or a period almost always does the job.
- Semicolons are rare. Use a period.
- Sentence-case headings. Title Case headings are a tell.
- Few abstract nouns. Words ending in -tion, -ment and -ity pile up into noun chains. The checker warns when they pass 6 percent of the words.

Fix the content, not the tells. Swapping a flagged word for a synonym leaves the sentence empty. Put the number, the name or the decision back, or delete the sentence.

### Word lists

The checker holds three tiers, listed in `../wordlist.txt` (regenerate with `python3 "$HOME/.agents/skills/doc-style/check_doc.py" --list-words`):

- Errors: words with no literal use in ordinary documents, plus stock phrases and structures.
- Warnings that allow a literal sense: pass `--allow-word unlock` to silence one after checking.
- Cluster warnings: words fine alone and a tell when four or more turn up together.

## 3. Structure and format

A premium document is quiet. The reader should see text, not furniture.

- Title, then the first paragraph. No subtitle, no byline block, no status line, no cover page, no table of contents under 6,000 words.
- A title is a plain noun phrase under 10 words, with no period.
- At most two heading levels for most documents, three as a hard limit. A heading is a noun phrase or plain statement of 2 to 6 words in sentence case, with no numbering, colon, emoji, all caps or em dash.
- A heading needs at least two paragraphs or a table under it. Otherwise merge it up.
- One idea per paragraph, 2 to 5 sentences. Break a paragraph when the idea changes.
- Lists for three to six parallel, full-sentence items, one level only, no bold lead-in. Use a numbered list only for steps in order.
- Tables only for data with rows and columns to compare. Never use a one-cell table as a callout box. Right-align a column that holds only numbers.
- At most one pull quote per document, as an indented quote paragraph with a thin left rule and no fill.
- No empty paragraphs for spacing, no horizontal rules, no page breaks except before an appendix, no icons, badges or callout boxes.
- Bold: a phrase or two in the whole document at most (plus upright bold on table headers and Heading 3). Italic for titles of works and a term on first use.
- Links read as words ("Stripe dashboard"), never a raw URL, and never "here" or "click here".
- Sources go in the sentence or a table column in short form: "Stripe dashboard, Nov 15, 2026".
- Acronyms: spell out at first use unless the reader uses it daily.

### Brand exception

A document that must keep another organisation's look (a logo, a brand colour, a template) is out of scope for the visual spec. Still run the cut and plain-copy passes, then check with `check_doc.py --brand`, which skips font, colour, fill, table-grid, margin and page-number rules. Do not restyle it.

### Dense documents

A logistics sheet or pitch-stats page is fine at 4 headings and 5 tables. Keep the cuts to text. Prefer a table over a list when each item has two or more attributes. Merge headings that hold under 30 words.

## Read aloud and hand-off

Read each paragraph out loud (or subvocalise it). Wherever you stumble, run out of breath, or hear yourself performing, fix the sentence and re-run `check_doc.py`.

Keep a short change list while you work (document type and target, words before/after and cut ratio, what was removed by category, every figure/name dropped on purpose, anything a reader might want back). Give the link or file and one sentence on what the document is. Do not describe the styling or list the rules followed. Include the change list only when the user asks, or when you cut a fact they may want back.
