---
name: subtract
description: "Use to simplify screens and flows by cutting, merging, hiding, or inferring controls, options, modes, and steps after inspecting rendered UI and code. Plan-first. Not for AI copy or chrome polish (unslop-ui)."
---
# Subtract

Remove what the user has to decide, tap, configure or step through, without losing anything the product needs. Copy and decoration belong to `unslop-ui`.

## 1. Look, in one round of calls

Read together: the screen, the store and handlers it calls, the views it opens or that open it, and the rendered picture (screenshot, preview or simulator). Search the whole repo, server included, for readers of each field: a toggle that only styles itself is dead, one read elsewhere is not. Follow each reader to the end before you say a control does nothing. If code or picture is missing, say so and mark what you could not check `Verify`.

## 2. Judge whole steps, then single controls

Steps go first because a removed sheet saves more than a removed button. Take the first that fits:

1. **Cut:** nothing reads it, it duplicates another path, or it guards something that can already be undone.
2. **Infer:** the app already knows the answer from its data, the last choice or a good default. Keep a way to override it.
3. **Merge:** two controls set the same value, or a sheet, step or edit mode does what could happen in place.
4. **Hide** in a menu or disclosure: most visits do not need it.
5. **Keep.**

**Never lose:** the main action; which mode you are in; error, empty and offline states and their way out; confirmation of anything that cannot be undone; accessibility names and input labels; consent, legal, price, Restore Purchases, subscription and account-deletion paths. These may move but must stay reachable in every state they apply to, including while something runs.

Not proven dead or replaced? Hide it or mark it `Verify`, never cut it.

## 3. Reply with the plan and stop

One numbered line per change, biggest gain first, at most 30 words. No preamble or sections:

`1. **Cut the send confirmation.** Undo already gives 10 s (actions.js:28). Saves a tap on every invoice.`

`Verify` items open with the question that decides them. Then one `Keeping:` line for what looks removable but is not, with reasons, and one `Bugs:` line with at most two, the ones a cut would make worse first. If everything earns its place, say "Nothing to subtract" and why in one sentence. Edit nothing until the user picks.

## 4. Make the picked changes

Apply only the picks, leave other bugs alone, and delete the state, handlers, props, views, strings and imports they orphan. Make every edit and render the result in one call, since you have already read the files. Compare it with the picture from step 1; fix gaps, broken focus order or lost mode cues. Report in under 60 words: numbers done, numbers skipped and why, and anything the user must decide.
