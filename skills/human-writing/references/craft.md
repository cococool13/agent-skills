# Craft moves: past "anti-AI" prose

Cutting AI tells gets you from 0 to 50. It removes the cringe, but often leaves behind **stiff "anti-AI" prose**: clipped 14-word sentences, comma-only punctuation, zero warmth, and a compliance-checklist cadence. These six craft moves take prose from "cleaned-up AI" to indistinguishable from a sharp human writer.

## Why AI prose (and "anti-AI" prose) sounds synthetic
Models write for the widest possible reader: they set up the stage, explain what the reader already knows, hedge symmetrically, balance every paragraph to the same weight, and wrap up with a lesson.

Naive "anti-AI" prompts fail for the same reason in reverse. Blanket rules ("12-20 word sentences, no fragments, no figures of speech, zero punctuation variety") turn sloppy AI prose into a sterile 14-word metronome that *also* reads like a machine. Real human writing is **asymmetric**: it starts inside shared context, spends 70% of the words on the one thing that matters, varies clause shape to match the thought, and stops when the point lands.

## 1. The Information Gradient (start inside shared context)
LLMs write as if an alien just walked into the room. They recap the topic, explain why it matters, and summarize what they just said. A sharp human assumes the reader is already in the room and starts at the **first delta**.

- **Raw AI:** "Following up on our Q3 partnership discussion, aligning our launch timelines is critical for maximizing impact. I wanted to reach out to see if you have time this week to sync on the remaining deliverables and ensure we're on track for October 15."
- **Stiff anti-AI:** "I am checking on the Q3 partnership. We need to align launch timelines. Do you have 20 minutes this week? We must confirm the October 15 deliverables."
- **Human:** "Still on for the Oct 15 launch? Got 20 minutes Thursday to lock the last two deliverables."

## 2. End-Weight (put the punch in the stress position)
Readers remember the last 3-5 words of a sentence (Joseph Williams' *stress position*). LLMs bury the real news in the middle and trail off with a weak `-ing` clause or abstract noun.

- **Buried:** "We cut cold-start latency from 4.2 seconds to 380 milliseconds by removing the eager cache warm-up, thereby improving user retention."
- **End-weighted:** "Removing the eager cache warm-up cut cold starts from 4.2 seconds to 380 ms."

## 3. Clause Variety Over Sentence-Length Caps
Do **not** cap every sentence at 20 words, and do **not** fake "burstiness" with LinkedIn parataxis (`Fast. Clean. Reliable.`). Vary *how* sentences are built:
- **Cumulative sentence** for an unfolding thought (main clause first, concrete details trailing naturally).
- **Short landing** (3-8 words) right after a dense thought, so the point actually registers.
- **Parenthetical aside** `(which nobody noticed until Tuesday)` for dry precision without an em dash.
- **Subordinate lead** (`When the build broke at 2 a.m., ...`) to break Subject-Verb-Object monotony.

## 4. Epistemic Asymmetry (take a side, leave minor knots untied)
LLMs love false balance ("While X offers advantages, it also presents challenges") and give every bullet the same 2-sentence weight. Humans don't:
- Commit to the judgment first. Add a caveat only if it changes what the reader should do.
- Spend 70% of the space on the one non-obvious point; compress the obvious context into half a clause.
- Stop on the last concrete detail or decision. Don't add a "Zoom-out" paragraph that explains the moral of the story.

## 5. Concrete Anchoring (kill dead metaphors, keep earned ones)
Never ban all figurative language—that strips the life out of essays and X posts. Instead, distinguish:
- **Dead abstract metaphors (cut):** "flywheel", "north star", "load-bearing", "the wedge", "unlock value", "tapestry", "substrate", "scaffolding".
- **Earned concrete images (keep if in source/voice):** physical, specific, slightly dry comparisons that make a mechanism immediately visible.
- **The 1% specificity rule:** If a paragraph makes a general claim ("deploying was painful"), pull the one raw detail already in the source ("three failed deploys because `wrangler.toml` pointed at staging") or flag `[need this: exact failure]`. Never fabricate a detail.

## 6. Anti-"Anti-AI" De-sterilization
After your first edit, inspect the draft for **over-correction**:
- Are 5+ sentences in a row sitting between 11 and 18 words (metronome rhythm)? Merge two related thoughts into one flowing sentence, or let a sharp point stand short.
- Did you strip out contractions (`do not`, `it is`, `we are`) in an email, DM, X post, or essay? Put them back.
- Did you replace every em dash with a comma, creating breathless comma splices? Split the sentence, use parentheses, or restructure the clause.
- Did you delete a real human aside ("honestly I'm still not sure about step 3") because it looked like a hedge? Put it back—genuine uncertainty is human; *hedging boilerplate* ("it may potentially be worth considering") is AI.

---

## Three-way benchmarks (Raw AI → Stiff Anti-AI → Human)

### External email
- **Raw AI:** "I hope this email finds you well! I wanted to reach out regarding the Stripe webhook issue you flagged yesterday. After conducting a thorough investigation, it's not just a timeout problem, it's a retry storm caused by our 502 responses, underscoring the need for idempotency keys. Please let me know if you'd like to hop on a quick call to align on next steps!"
- **Stiff anti-AI:** "Thank you for flagging the Stripe webhook issue. I investigated it yesterday. Our 502 responses caused a retry storm. We need idempotency keys. Do you have 15 minutes today to discuss next steps?"
- **Human:** "Found the webhook bug from yesterday: our 502s triggered a Stripe retry storm because we weren't checking idempotency keys. I'll ship the fix by 3pm, or grab 15 minutes before then if you want to review the diff first."

### X post
- **Raw AI:** "Here's the thing about shipping fast: it's not about working harder. It's about removing friction. When your CI takes 18 minutes, you stop running tests. You lose flow. You ship bugs. The result? Slower teams, worse products, and burned-out engineers. Let that sink in."
- **Stiff anti-AI:** "Slow CI hurts shipping speed. When CI takes 18 minutes, engineers stop running tests. They lose focus and ship more bugs. Fast CI prevents these problems."
- **Human:** "An 18-minute CI pipeline doesn't just cost 18 minutes. It teaches everyone on the team to stop running tests locally, batch risky edits into giant PRs, and pray on merge. Cutting ours to 90 seconds fixed more bugs than any code-review checklist we ever wrote."

### Essay paragraph
- **Raw AI:** "In today's rapidly evolving software landscape, choosing the right database serves as a pivotal decision that underscores long-term scalability. While Postgres offers robust relational guarantees, it also introduces operational complexity, highlighting the importance of thoughtful architecture. Ultimately, teams must balance performance, reliability, and maintainability."
- **Stiff anti-AI:** "Choosing a database is an important decision for software teams. Postgres gives you strong relational guarantees. It also adds operational work. Teams must balance performance and maintenance."
- **Human:** "Almost every early-stage team that agonizes over database choice ends up in the same place two years later: wishing they had just picked Postgres on day one and spent the saved month talking to users. Yes, you'll eventually have to learn how vacuuming and connection pooling work—probably around the time you can afford someone who enjoys that."
