---
name: human-writing
description: "Use on any prose or copy (not code) before it is shown or sent: cuts filler, removes AI tells, keeps the writer's voice, and runs a self-check."
---
# Human writing

Copy only. Code isn't covered: build it with `/ponytail` and gate it with `/ponytail-review`.

human-writing wins for all prose and copy, and pstack `unslop` is only for code comments, commit text and READMEs.

Anything sent or published as Cohen starts at [Cohen voice](sand-workflow:cohen-voice). Where the two disagree on a word, a filler or a typo, Cohen voice wins. Run this even on drafts the user calls fine.

**Hard rule.** Change wording, never meaning. Every fact, name, number, price, date, link and claim comes out unchanged or becomes a visible gap: `[need this: what]`. Never invent a number, customer, quote, anecdote or "specific detail". Quotes, titles, names and other people's words stay verbatim.

## Why tells exist
A model picks the choice that suits the widest reader. A person picks for one reader. Each tell is that default: a sentence that announces importance instead of adding a fact, rhythm applied by rule, an ordinary fact dressed as pivotal, formatting applied by rule, chat leftovers, or a reply that re-explains what the reader knows. Word lists age fast ("delve" dropped off sharply in 2025). The structural habits stay. Fix the structure. Don't swap synonyms.

## The pass
1. **Reader and ask.** One line: who reads it, what they do next. The ask goes in sentence one or two.
2. **Facts.** List names, numbers, dates, prices, links, the ask. They all survive.
3. **Cut first.** Delete before you rewrite. Every sentence must give the reader something they lack. Cut closers that repeat, run-ups, section intros that announce, hedges added "to be safe", and a first or last paragraph that only frames. For long documents use the measured ladder in [Doc style](sand-workflow:doc-style).
4. **State the point.** For each tell in `tells.md`, rewrite the sentence around its main point. Don't patch phrase by phrase. Strong tells (marked S): act on one sighting. Weak tells (W): act only when two or more show up in the same passage.
5. **Write plain** (next section).
6. **Check.** Run `lint.py` on anything over a few lines, then the self-check below. Read it aloud once.

## Write plain (STE-100-ish)
- 12 to 20 words a sentence. Hard cap 25 for explanation, 20 for steps. One idea per sentence, one instruction per step.
- Active voice with a real subject. Name who acts.
- Plain word: use, help, many, if. One name per thing. Repeat it. Don't cycle synonyms.
- Verbs over noun phrases: "decide", not "make a decision".
- Say what it does, or give the number. No figure of speech where a literal phrase exists ("load-bearing", "a dial worth turning").
- No noun stacks over three words. Keep articles. No "and/or", "etc.", arrows or symbol shorthand.
- One idea per paragraph, six sentences at most. Break where the subject changes.
- Let length follow content. Don't engineer rhythm. If three sentences in a row run the same length, merge or reorder them. Don't add fragments.
- Not STE: contractions stay, headings use sentence case.

Punctuation: no em or en dashes, no ` -- `, few semicolons, no exclamation points, straight quotes, a colon only before a list or example. Don't swap each dash for a comma. Rewrite the sentence or end it. Text made only of commas, periods and even sentences is a tell now too.

## Voice
- With a sample or profile, match its sentence length, punctuation and openers. The sample beats this skill's lists.
- Cohen: contractions, his fillers ("also", "I think", "that being said"), run-ons and light typos are his. Don't polish him. Never add typos or "mistakes" to sound human.
- No sample: match the kind of text. Personal writing keeps the writer's opinions and asides. Reference and technical text stays neutral. Don't add opinions or reactions the writer didn't have.
- Casual chat from a person is usually human already. Leave it unless two unrelated tells appear or it has chatbot residue.

## Channels
- **Email.** Subject under 50 characters, sentence case. Teammates: 2 to 5 sentences. External: 3 to 6. One ask on its own line. No "hope this finds you well", "circling back", "reach out", "please don't hesitate", or an offer to help as the closer. Sign-off per Cohen voice.
- **DM, Slack, iMessage.** 1 to 4 sentences, ask first, no greeting essay.
- **X.** One hook line that is a fact or claim. 3 to 8 short lines. One detail only the author could write. No hashtag stack, "thread" emoji, "Here's the thing", not-X-but-Y hook, engagement bait or emoji strings. Replies lead with the point. Check length against the account's limit.
- **Docs, briefs, reports.** [Doc style](sand-workflow:doc-style) owns the look. This skill owns the words. Answer first. Few headings. No "Key takeaways". No bold-label bullets. End on the decision or next step, not a recap.
- **App copy.** Verb on every button. An error says what happened and what to do next. No "Oops", no exclamation points, no "seamless", no "journey". Same word for the same thing on every screen. Use the strict STE caps.
- **Ads and listings.** Concrete nouns, real numbers, names. Open on a hard fact, challenge or number. No claim without proof. Each line in a stack adds a fact ("More leads. More calls." fails). Respect platform limits and policy. Urgent explainer with stakes: short lines, first names only.
- **Research and handoff notes.** Answer first, then a short sourced list. Mark what is unverified. No bold takeaway lists.
- **Prompts for other models.** Say what to do, not what to avoid. Concrete "Done means". See [Prompt rewrite](sand-workflow:prompt-rewrite).

## Output
Editing supplied text: show the edited version, then the five biggest changes. No tells found: return it unchanged and say so. Long files: edit prose only. Leave code, data, front matter and link targets alone.

## Self-check
1. Could the reader act after the first two sentences?
2. Does every fact from the inventory survive, and is every gap visible?
3. Does any sentence announce a point instead of making it? Does any one-line paragraph repeat the one before?
4. Any "not X but Y", pair of negation then correction, triad that isn't three real items, or "-ing" tail that adds no fact?
5. Any word from the era table in `tells.md` that a plainer word replaces?
6. Any adjective claim without a number or example?
7. Any hedge beyond one "may"? Any "experts say" without a name?
8. Any chat leftover: offer, praise, "hope this helps", question closer on a deliverable?
9. Dashes, bold, emoji, exclamation points, title case, decorative headings: gone?
10. Read aloud: would this writer say it to this person? If not, cut the line and don't reword it.

## Limits
This edits for human readers. It doesn't promise to pass AI detectors, and it isn't for academic-integrity evasion. Detectors read model artifacts, not these tells. A tell is evidence, not proof: people write triads and em dashes too. Leave a watched phrase alone inside a quote, a title, a name, or a passage that discusses it. Text from before 30 Nov 2022 isn't AI-written.

Files: `tells.md` (the tells, strongest first), `sources.md` (where each rule comes from, with licenses), `lint.py` (box-only checker; `python3 lint.py draft.txt`; add `--strong` for strong tells only).
