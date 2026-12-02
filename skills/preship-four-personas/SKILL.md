---
name: preship-four-personas
description: "Review customer-facing copy or pages via Customer, Competitor, Skeptic, and Conversion lenses. Not for live browser QA (launch-qa-five-personas) or code edits."
context: fork
argument-hint: "<file path, URL, or pasted copy> [ICP and success action]"
---

# Pre-ship 4-persona review

`launch-qa-five-personas` owns live browser UX, links, and runtime checks on the preview or live URL. This skill owns messaging, claims, and positioning. Review only: never edit code, deploy, push, submit, or loosen tests.

## Inputs

State what you used:
- **Artifact:** file path, URL, or pasted copy (landing page, pricing, ad, email, onboarding, App Store listing, or marketing page).
- **ICP:** who it is for in one line.
- **Success action:** the one action the reader should take.

## Deterministic pre-pass (for copy files)

When reviewing local copy files, run the prose linter first and include any strong tells as evidence:

```bash
python3 "$HOME/.agents/skills/human-writing/lint.py" <copy-file> --strong
```

(If reviewing pasted copy, pipe it on stdin or note `not run` if no shell is available.)

## Personas (same artifact, four passes)

1. **CUSTOMER** — Be the exact buyer. Flag confusion, irrelevance, claims you would doubt, and what would make you leave. Check that the promise matches what the product actually does.
2. **COMPETITOR** — Work for the strongest rival. Flag weak spots, easy attacks, copyable positioning, and lines that sound like every other AI or productivity app.
3. **SKEPTIC (copy & claims)** — Every claim needs proof. Flag vague, exaggerated, or unsupported statements; missing privacy, terms, renewal, or price disclosures in the copy; numbers or testimonials with no source.
4. **CONVERSION** — Top to bottom. Flag every place someone must stop, think, search for context, or guess the next click: any CTA whose action isn't clear in 3 seconds, any price without billing cadence, any value-to-price gap, or any unclear checkout/TestFlight handoff.

## Output

1. **Verdict (line 1):** `SHIP` or `BLOCK`.
2. **Findings table**, sorted by severity then impact:

| # | Severity | Persona(s) | Finding | Change (where + what) | Why | Evidence |
|---|----------|------------|---------|----------------------|-----|----------|

- **Severity:** `Blocker` (can't trust / can't act / missing legal or price proof) · `Major` (real friction or weak claim) · `Nit` (polish).
- **Evidence required:** `file:line`, an exact quoted line from pasted copy, a local command + its output (e.g., `lint.py`), or a screenshot path. No invented metrics.
3. **Top 5 changes only** (combined across all four passes — capping at 5 forces prioritization instead of dumping a rewrite wishlist the author will ignore). Exact where + what + why. Not a full rewrite.
4. **Not run:** any check you could not run, and why.

## Done when

- Deterministic pre-pass ran (when applicable) and all four personas reviewed the same artifact.
- Every finding has severity and evidence.
- Top 5 changes listed; verdict is `SHIP` (no blockers) or `BLOCK` (blockers named).
- Nothing was edited, deployed, pushed, or submitted.
