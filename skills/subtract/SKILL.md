---
name: subtract
description: "Strip unnecessary copy, labels, icons, buttons, options, and chrome from any front-facing screen (SwiftUI, web, screenshots). Shows a keep/cut/merge/hide plan first."
---
# Subtract

**Core rule:** Cut the extra words and elements. If the screen stops making sense, fix the layout instead of putting words back — extra copy masks weak hierarchy and slows scanning, while layout fixes solve comprehension permanently.

Apply the same aggression to marketing pages and in-app screens.

## Scope
- Subtract, merge, or hide visible copy, chrome, buttons, and options. Never change logic, data, or behavior.
- Unlike `unslop-ui`, this skill **may** cut, merge, or demote buttons and hide options behind a More step.
- Do not duplicate other skills: fonts and icon libraries belong to `design-guard`; prose and voice to `human-writing`; colors, typography, and motion to `unslop`.

## Workflow
1. **Inventory.** List every visible element top to bottom (code, screenshot, or artboard), including empty, loading, and error states.
2. **Verdict.** Assign one verdict per element, citing the keep-test number (T1–T9) or guardrail (G1–G8):
   - **keep** — passes its test or a guardrail.
   - **cut** — remove the element and any wrapper, spacing, import, or string that exists only for it.
   - **merge** — fold duplicate controls or repeated cues into one element.
   - **hide** — move a real feature or setting behind a More menu, `DisclosureGroup`, `<details>`, or Advanced section.
3. **Layout fix.** When a cut leaves meaning unclear, propose a layout fix (grouping, order, spacing, tighter control label, or showing state directly). Never add a new tagline or helper line.
4. **Plan and stop.** Output:
   - A table: `Element | Verdict | Test/Rule | Fix`
   - Before/after counts: words, buttons, visible options.
   - If every element passes, state **Nothing to cut** and stop.
   - **Wait for user approval before editing.**
5. **Apply** (only after approval):
   - Edit copy at its source (props, constants, i18n keys), not by hardcoding in a component.
   - Delete orphaned wrappers, lone-child containers, dead imports, unused strings, and leftover gaps.
   - Build or preview and verify primary paths and accessibility names remain intact.
6. **Report.** Final before/after counts, items kept under guardrails, and any owner decisions (such as unverified marketing claims).

## Keep-tests (binary verdicts)

Apply in order. If a guardrail (G1–G8) matches, **keep** overrides the test.

- **T1. Copy, subtitles, helper text, reassurance footnotes.** *Does it state a concrete fact the user cannot see from the title, control, or data (a format, limit, date, count, price, or irreversible consequence)?*
  No → **cut** (kills intros, slogans, "No credit card required", "Powered by AI", and tooltips/captions narrating controls). Yes → **keep** the fact only.
- **T2. Eyebrows, kickers, decorative numbers.** *Would removing it break a real ordered sequence (checkout steps, install commands) or leave the section unidentifiable?*
  No → **cut**. Feature cards are not a sequence; a heading already names the section.
- **T3. Item blurbs (cards, menus, settings rows).** *Can the user tell items apart from their titles alone?*
  Yes → **cut**. No (e.g., plan tiers, technical settings) → **keep** only on the items that need it.
- **T4. Headings.** *Does it repeat the nav title, page title, or the first line directly under it?*
  Yes → **cut**. Max one heading per section.
- **T5. Icons and emoji.** *Is the icon the control itself (with an accessible name), a consistent row-action icon in a menu/toolbar, or encoding state the text omits?*
  No → **cut** (kills emoji in labels, icons in tinted boxes above cards, and icons repeating adjacent text; decorative icons add visual noise without improving scan speed).
- **T6. Buttons, links, and CTAs.**
  - Same destination/action as another visible control → **merge** into the stronger one.
  - Not the single primary next step of the view → **demote** (secondary link/text button) or **hide** (overflow menu). Max one primary CTA per view — competing primary buttons split attention and stall the decision.
  - Generic label ("Learn more", "Submit", "Get started") → **keep** control, rename to verb + object from the code's actual action/href ("Save draft"), matching downstream toast/confirmation wording. Cut decorative `→`; keep `↗` for external links.
- **T7. Options, settings, and features.** *Would most users need this on a first or routine visit?*
  Yes → **keep** visible. No → **hide** behind More / Advanced / overflow. Never delete a real feature.
- **T8. Badges, dots, dividers, and wrapper chrome.**
  - *Real-state test:* Is the badge, pill, dot, or accent border bound to live state or a conditional (`isLive`, `count > 0`, `role="alert"`)? Static markup ("NEW", "PRO", pulsing dot, decorative left border) → **cut** (static badges train users to ignore real status indicators).
  - *Chrome test:* Does a divider, border, or card box separate items that whitespace does not already separate? No → **cut** (never nest cards inside cards — redundant borders add visual weight that spacing already solves).
- **T9. Duplicates.** *Is the same fact or label shown twice in one block (label + matching placeholder, header + card title, KPI + redundant percent/caption, chained `·` status strings)?*
  Yes → **keep** the single strongest cue (in forms, always keep the visible label), **cut** or **merge** the rest.

## Guardrails (never cut)
- **G1. Legal and compliance.** Privacy notices, consent, cookie/GDPR/CCPA disclosures, regulated claims, and required attribution.
- **G2. App Store and platform requirements.** Restore Purchases, Manage Subscriptions, account deletion paths (where account creation exists), EULA/Terms/Privacy links, and required review disclosures.
- **G3. Pricing and subscription disclosures.** Total billed price, billing cadence, auto-renewal notice, free-trial duration and post-trial price, currency, and promo/tax terms.
- **G4. System permission context.** Pre-permission explanations or `Info.plist` usage strings where removal causes a blind OS prompt or App Review rejection.
- **G5. Accessibility names and form labels.** `aria-label`, `alt`, `accessibilityLabel`, and visible labels bound to inputs (placeholders never replace labels). If an icon-only control loses clarity, keep a short label.
- **G6. System states and recovery.** Error, empty, loading, and offline states plus their recovery actions. Cut apologies ("Oops!", "Sorry!") and filler; keep what happened and the next step.
- **G7. Destructive safeguards.** Confirmations and undo controls for irreversible actions.
- **G8. Reachability and real data.** Never strand the only path to a feature (hide, don't delete). Never invent numbers or rewrite unverified claims (e.g., "10,000+ users"); flag them for the owner.

## By surface
- **SwiftUI:** Remove unused `Text`, `Label`, `Image(systemName:)`, and wrapper `VStack`/`GroupBox`. Keep `.accessibilityLabel`. Hide rare options in `Menu`, `DisclosureGroup`, or a secondary `NavigationLink`.
- **React / Astro / Next:** Remove unused copy constants, i18n keys, icon imports, and single-child wrappers. Hide rare options in an overflow menu, `<details>`, or Advanced panel.
- **Screenshot:** Reference elements by visible text or region. Output the plan table only; do not invent code.

## Examples

### 1. SwiftUI screen (Note detail)
- **Before:** Nav title "Notes" + body heading "Your Notes" + subtitle "Capture thoughts effortlessly" + icon-with-label `[+] New Note` + toolbar buttons `Share`, `Duplicate`, `Export PDF`, `Pin`, `Delete`.
- **Plan:** Cut "Your Notes" (T4), cut subtitle (T1), keep `New Note` as primary CTA and drop redundant `+` if label stays or keep icon-only `+` with `.accessibilityLabel("New Note")` (T5), hide `Duplicate`/`Export PDF`/`Pin`/`Delete` inside toolbar `Menu` ("More"), keeping `Share` secondary (T6, T7).
- **After:** Nav title "Notes", one primary `+` button, `Share`, and `•••` menu.

### 2. Landing-page hero
- **Before:** Pill `● NOW IN BETA` + Eyebrow `WORKFLOW AUTOMATION` + H1 "Ship faster. Think less." + 2-sentence intro + primary `Get started →` + secondary `Book a demo` + tertiary `Watch video` + footnote "No credit card required · Cancel anytime".
- **Plan:** Cut static pill (T8), cut eyebrow (T2), tighten H1 to what the product does from page facts (T1), cut intro if product visual/H1 already states it (T1), rename primary to "Start free trial" without `→` (T6), demote `Book a demo` to text link, move `Watch video` to product preview (T6), cut reassurance footnote unless tied to a real trial/billing disclosure (T1, G3).
- **After:** Specific H1, one primary CTA, one quiet link, product preview.

### 3. Settings screen
- **Before:** Section "General Settings" with caption "Configure how the app behaves" + rows: Theme (with blurb "Choose light or dark"), Notifications (with icon + blurb), Export JSON, Debug logs, Reset cache, Restore Purchases, Delete Account.
- **Plan:** Cut section caption (T1), cut "Settings" from heading → "General" (T4), cut self-evident row blurbs and decorative row icons (T3, T5), hide Export JSON / Debug logs / Reset cache under `DisclosureGroup("Advanced")` (T7), **keep** Restore Purchases and Delete Account visible (G2, G7).
- **After:** "General" with Theme, Notifications, collapsible "Advanced", and Account/Billing guardrails intact.
