---
name: human-writing
description: "Edit existing prose, emails, X posts, and essays to remove AI tells, avoid stiff anti-AI prose, and match a sharp human voice. Not for code, net-new marketing copy (neon-writer), or doc layout (doc-style)."
---
# Human writing

## Boundaries (the prose triad)
- **`human-writing` (this skill):** edits existing prose, notes, emails, DMs, X posts, essays, and personal Cohen messages. Strips AI tells without sterilizing cadence or voice.
- **`neon-writer`:** drafts net-new product, UI, App Store, or marketing copy via Gemini 4 Neon.
- **`doc-style`:** owns typeset document layout, visual hierarchy, and formatting for `.docx`, PDF, Google Docs, and HTML reports.
- **Code, comments, and commits:** not covered here (write directly; use `ponytail` / `ponytail-review` for code).

Where a writer's voice sample or Cohen's personal voice disagrees with any rule below, the voice wins. Run this pass even on drafts the user calls fine.

**Hard rule (meaning lock).** Change wording and structure, never meaning. Every fact, name, number, price, date, link, and claim survives unchanged or becomes a visible gap: `[need this: what]`. Never invent an anecdote, number, customer, quote, or "specific detail" to sound human. Quotes, titles, names, and other people's words stay verbatim.

## Why AI prose (and "anti-AI" prose) sounds synthetic
Models write for the widest possible reader: they set up the stage, explain what the reader already knows, hedge symmetrically, balance every paragraph to the same weight, and wrap up with a lesson.

Naive "anti-AI" prompts fail for the same reason in reverse. Blanket rules ("12-20 word sentences, no fragments, no figures of speech, zero punctuation variety") turn sloppy AI prose into a sterile 14-word metronome that *also* reads like a machine. Real human writing is **asymmetric**: it starts inside shared context, spends 70% of the words on the one thing that matters, varies clause shape to match the thought, and stops when the point lands.

## The pass
1. **Reader, shared context, and ask.** One line: who reads it, what they already know (skip it), and what they do next. For emails, DMs, and memos, the ask or answer goes in sentence one or two.
2. **Fact lock.** List every name, number, date, price, link, and claim. All must survive.
3. **Voice DNA (when samples exist).** Never describe voice with vague adjectives ("casual, punchy"). If you have 2+ real samples from the author, extract a quantitative profile first:
   ```bash
   python3 "$HOME/.agents/skills/human-writing/lint.py" --profile sample1.txt sample2.txt --out /tmp/voice.json
   ```
   Match its sentence-length spread, contraction rate, opener habits, and punctuation.
4. **Cut the scaffolding first.** Delete before rewriting: framing intros, stage-setting run-ups, symmetrical "on the other hand" filler, restating the reader's prompt/thread, and wrap-up sentences that repeat the previous paragraph.
5. **Rewrite for human cognition (not synonym swaps).** Apply the structural fixes in [tells.md](tells.md) and the six craft moves in [references/craft.md](references/craft.md):
   - **Information gradient:** enter mid-thought at the first thing the reader lacks; stop on the last concrete fact or next step.
   - **End-weight:** put the sharpest noun, number, or twist in the last 3-5 words of the sentence.
   - **Clause variety over word caps:** let a complex thought unroll in a 30-word cumulative sentence, then land on a 5-word beat. Never force artificial 12-20 word uniformity (except strict 20-word UI microcopy in `app`).
   - **Epistemic asymmetry:** commit to the point before adding a caveat; only keep a caveat that changes what the reader does.
   - **Concrete anchoring:** keep real numbers, exact nouns, and earned concrete images from the source; kill dead abstract metaphors ("flywheel", "north star", "load-bearing").
   - **Anti-"anti-AI" de-sterilization:** restore contractions in casual channels, allow parenthetical asides and natural short beats, and break comma-only flatness.
6. **Channel calibration.** Apply [references/channels.md](references/channels.md) (`email`, `dm`, `x`, `essay`, `doc`, `app`, `ad`, `research`).
7. **Lint and read aloud.** Run the linter on any draft over 3 lines (passing `--match-profile` when you extracted a voice profile), then read it aloud once:
   ```bash
   python3 "$HOME/.agents/skills/human-writing/lint.py" draft.txt --channel email
   python3 "$HOME/.agents/skills/human-writing/lint.py" draft.txt --channel essay --match-profile /tmp/voice.json
   ```
   Flags: `--strong` (strong tells only), `--json` (machine output), `--profile` (extract Voice DNA), `--match-profile` (check voice drift), or pipe text on stdin.

## Voice & punctuation defaults
- **With a sample or profile:** the sample overrides every default below.
- **Cohen's personal voice (no sample given):** direct, warm-dry, contractions on, his natural fillers ("also", "I think", "that being said"), occasional run-ons, zero em/en dashes (`—`, `–`, ` -- `), straight quotes, at most one semicolon per 500 words, zero exclamation points in deliverables. Never polish away his voice, and never inject fake typos or slang to "sound human".
- **Other writers / no sample:** match the medium. Personal emails, X posts, and essays keep contractions, cadence shifts, and the author's opinions. Technical and reference docs stay clean and neutral; never invent opinions the author didn't express.
- **When not to edit:** leave short casual human chat alone unless two unrelated tells or chatbot residue appear. Over-editing short messages makes them sound synthetic.

## Output
Editing supplied text: show the edited version, then the 3-5 highest-leverage structural changes (not a list of word swaps). No tells found: return it unchanged and say so. Long files: edit prose only; leave code, data, front matter, and link targets untouched.

## Self-check (read aloud)
1. **Fast entry:** does sentence 1-2 give the reader something they didn't already know, or does it clear its throat?
2. **Fact lock:** did every name, number, date, price, and link survive verbatim, with gaps marked `[need this: ...]`?
3. **No staging:** zero "not X, it's Y" (unless countering a real belief), zero staged run-ups, zero "-ing" summary tails, zero one-line bow-wrapping closers?
4. **No anti-AI stiffness:** read two paragraphs aloud. Is there a flat 14-word metronome, robotic staccato (`No fluff. No noise. Just signal.`), or unnatural missing contractions?
5. **Voice test:** would this exact person actually say this out loud to this exact reader? If a line feels performed, cut it rather than polishing it.

## Limits
This skill edits for human readers, not to game AI detectors or evade academic-integrity policies. A single tell is a signal, not proof; human writers use triads and em dashes too. Leave watched phrases alone inside quotes, titles, names, or non-native English idioms that carry genuine meaning.

Files: [tells.md](tells.md), [references/craft.md](references/craft.md), [references/channels.md](references/channels.md), [sources.md](sources.md), [lint.py](lint.py).
