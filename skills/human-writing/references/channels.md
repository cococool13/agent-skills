# Channel rules

Apply these channel-specific rules on top of the core `human-writing` pass. A supplied voice profile always overrides channel defaults.

- **Email (`--channel email`).** Subject under 50 characters, sentence case. Teammates: 2-5 sentences; external: 3-6. Enter mid-context (skip "hope this finds you well", "circling back", "I wanted to reach out", "please don't hesitate"). Put the ask or decision on its own line near the top. Keep natural contractions; sign off in the writer's voice.
- **DM / Slack / iMessage (`--channel dm`).** 1-4 sentences, ask or answer first, no greeting essay. Leave casual human phrasing, lowercase starts, and light asides untouched unless clear AI residue is present.
- **X (`--channel x`).** Open on a concrete claim, tension, or observation—never "Here's the thing", "Unpopular opinion:", or "It's not X, it's Y". 3-8 lines with real rhythm variation (not bro-poetry parataxis `No fluff. No noise. Just signal.`). Include one concrete detail only the author could write (from the source; never fabricated). Zero hashtag stacks, thread emoji, or engagement-bait closers. Replies lead straight with the point.
- **Essay / Substack / long-form (`--channel essay`).** Enter *in media res* on a concrete scene, claim, or tension rather than a throat-clearing thesis. Let sentence length breathe—mix 25-40 word cumulative sentences with crisp 4-8 word landings. Spend 70% of the words on the non-obvious core; compress setup. Keep concrete, earned metaphors and parenthetical asides; end on an image or sharpest implication, never a "In conclusion / To summarize" recap.
- **Docs, briefs, reports (`--channel doc`).** `doc-style` owns layout and typography; this skill owns the words. Answer first, short sentence-case headings (<= 8 words), no "Key takeaways", no bold-label bullets. End on the decision or next step, not a recap.
- **App UI microcopy (`--channel app`).** Strict 20-word cap per instruction/message (the one place STE-100 rules still apply). Verb on every button. Errors state what happened and what to do next. No "Oops", no exclamation points, no "seamless" or "journey". One name per concept across every screen.
- **Ads and listings.** Concrete nouns, real numbers, named proof. Open on a hard fact or specific problem. Every line adds a new fact ("More leads. More calls." fails). Respect platform limits.
- **Research and handoff notes.** Answer first, then a short sourced list. Mark gaps explicitly. No bold takeaway lists.
- **Prompts for other models.** State what to do and observable "done" criteria; use `prompt-rewrite`.
