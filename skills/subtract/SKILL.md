---
name: subtract
description: "Use to simplify screens and flows by cutting, merging, hiding, or inferring controls, options, modes, and steps after inspecting rendered UI and code. Plan-first. Not for AI copy or chrome polish (unslop-ui)."
---
# Subtract

Remove structural and interaction weight from a screen and its immediate flow without breaking what makes the product work.

## Scope & Boundary
- **Owns:** Product, IA, and interaction subtraction — controls, options, modes, sections, navigation, settings, and intermediate steps.
- **Complements `unslop-ui`:** `unslop-ui` handles AI copy tells, eyebrows, decorative badges, and chart clutter. Do not repeat its copy rubric here; focus on what the user has to decide, tap, configure, or step through.
- **No arbitrary caps:** Never apply fixed numeric quotas (such as "max 1 button" or "max 1 heading"). Every keep or cut follows the screen's Primary Job and code + visual evidence.
- **Layout over copy:** If removing an element leaves meaning unclear, fix hierarchy, grouping, or direct state display — never add helper text back.

## Step 1: Inspect Both Rendered UI and Code
Never propose changes from code alone or from a screenshot alone.

1. **Inspect the rendered screen** (live preview, running simulator, or screenshot) to judge actual visual weight, crowding, competing actions, and scan order — source code hides how loud a control looks at runtime.
2. **Trace the code** for the target view/component: read its state, handlers, props, bindings, and call sites.
3. **Trace one hop out** to parent, sibling, and downstream views/sheets/routes to see whether another path duplicates the control, whether an intermediate step is redundant, or whether the app already has the data to infer a choice.
4. **Screenshot-only fallback:** If code is unavailable, state that upfront. Any candidate whose behavior, callers, or reachability cannot be proved visually goes to **Verify Before Cutting**, never `Cut`.

## Step 2: Screen Brief & Load-Bearing Floor
Establish this before evaluating a single cut.

- **Primary Job:** One sentence naming what the user came to this screen to accomplish.
- **Load-Bearing Floor (Explicit Keeps):** Name the concrete elements on this screen that must stay and why. Check all six categories:
  1. **Core loop controls** — the primary path to complete the Primary Job.
  2. **Current-mode orientation** — titles, active filters, or state indicators required to know where you are and what mode is active.
  3. **System states & recovery** — error, empty, loading, and offline states plus their concrete next step.
  4. **Destructive-action clarity** — confirmations or undo paths for irreversible actions.
  5. **Accessibility & form labels** — `accessibilityLabel`, `aria-label`, `alt`, and visible labels bound to inputs (placeholders never replace labels).
  6. **Legal, platform & billing requirements** — privacy/consent notices, pricing/billing/trial disclosures, pre-permission context, Restore Purchases, Manage Subscriptions, and account deletion paths.

**Hard Safety Rule:** If code + visual evidence cannot prove an element is dead, duplicated, or safely replaceable, **never** propose `Cut`. Propose `Hide` (progressive disclosure) or place it in **Verify Before Cutting**. Never strand the only path to a real feature without proving it is unused or replaced.

## Step 3: Run the 5 Subtraction Lenses
Evaluate the screen and its one-hop neighbors through all five lenses:

1. **Infer / Default instead of ask (`Infer`)** — Replace pickers, toggles, filters, or setup modals with smart defaults, remembered last-used choices, or state derivable from existing data/context. Asking the user for something the app already knows taxes every visit.
2. **Merge & collapse (`Merge`)** — Combine overlapping controls, redundant tabs/sections, or separate "Edit" modes into direct manipulation (inline edit, tap-to-toggle, swipe action, single unified control).
3. **Hide via progressive disclosure (`Hide`)** — Move 5%-of-the-time controls, power settings, or secondary metadata into an overflow `Menu`, sheet, `DisclosureGroup`, `<details>`, or Advanced section so rare tasks stop taxing 95% of visits.
4. **Cut dead, redundant, or premature weight (`Cut`)** — Remove duplicate entry points, unused options, defensive chrome (nested cards, redundant wrappers/headers), or controls wired to rarely-needed or no-op state — only when code proves removal is safe.
5. **One-hop flow simplification (`Cut` / `Merge` / `Infer`)** — Proactively flag when an entire intermediate sheet, confirmation step, wrapper view, or tab can disappear, even if the user only named one screen.

## Step 4: Output the Numbered Plan & Stop
**Never edit files before user approval.** If every element earns its place, output the Screen Brief, Load-Bearing Keeps, and **Nothing to subtract**, then stop.

Structure the plan for fast cherry-picking (so the user can reply "do 1, 2, 5; skip 3"):

1. **Screen Brief & Load-Bearing Keeps** — Primary Job + bulleted keeps with reason.
2. **Bold Structural Moves** — High-leverage `Cut` / `Merge` / `Hide` / `Infer` moves, including one-hop flow simplifications.
3. **Screen-Level Simplifications** — Focused control, option, section, and chrome reductions on the target screen.
4. **Verify Before Cutting** — Candidates where code + visuals cannot prove usage, intent, or downstream callers; state the exact question to confirm before cutting.

Number items continuously across sections 2–4. Every numbered item must include all five fields:
- **Action:** `Cut` | `Merge` | `Hide` | `Infer` (in section 4: `Verify → Cut` or `Verify → Hide`)
- **Risk:** `Safe` (verified redundant UI removal/hide) | `Behavioral` (changes default, collapses mode, or relocates a control) | `Structural` (removes a sheet/step/tab or alters navigation/state flow)
- **Where:** `file:line` + visual area on screen
- **Why it's safe:** Concrete code evidence (call sites, duplicate path, derivable state, unused handler)
- **Concrete UX gain:** Observable workflow improvement (never vague claims like "looks cleaner" or "reduces clutter")

Wait for the user's selection before editing.

## Step 5: Execute Approved Items & Prove Visually
Apply **only** the numbered items the user approved:

1. **Remove all dead weight left behind:** Delete orphaned state variables, handlers, props, bindings, helper components, lone-child wrappers (`VStack`/`GroupBox`/`div`), unused copy/i18n keys, and dead imports. Leaving dead wiring behind causes drift and future bugs.
2. **Preserve contracts:** Keep accessibility names, keyboard/focus order, and every Load-Bearing Floor invariant intact.
3. **Re-inspect the rendered screen (before vs. after):** Build/preview and compare the rendered result against the pre-edit screen. Check for layout holes, broken alignment, orphaned spacing, or clipped hierarchy, and fix them before finishing.
4. **Report:** List applied item numbers, skipped/deferred items, dead code cleaned up, and visual verification result.

## Example Plan Format

**1. Screen Brief & Load-Bearing Keeps**
- **Primary Job:** Log a completed workout set and move to the next exercise with minimal taps.
- **Load-Bearing Keeps:** Weight/reps steppers and primary `Log Set` button (core loop); active exercise title + set counter `Set 2 of 4` (current-mode orientation); `Delete Workout` confirmation dialog (destructive safeguard); inline validation banner on invalid weight (error recovery).

**2. Bold Structural Moves**
1. **Collapse `EditSetSheet` into inline row editing**
   - **Action:** `Merge` | **Risk:** `Structural`
   - **Where:** `WorkoutView.swift:142` (set row tap) + `EditSetSheet.swift:18` (modal sheet)
   - **Why it's safe:** `EditSetSheet` only edits `weight` and `reps` on the same `@Bindable WorkoutSet` already rendered in `WorkoutView`; no other screen presents `EditSetSheet` (`grep` confirms 1 call site).
   - **Concrete UX gain:** Eliminates a full modal presentation and `Save`/`Cancel` round-trip when fixing a typo mid-workout.

**3. Screen-Level Simplifications**
2. **Infer rest-timer duration from exercise history instead of showing a 3-pill picker**
   - **Action:** `Infer` | **Risk:** `Behavioral`
   - **Where:** `WorkoutView.swift:88` (footer bar above `Log Set`)
   - **Why it's safe:** `ExerciseStore.lastRestSeconds(for:)` is already persisted on `Exercise` (`ExerciseStore.swift:64`); the user can still adjust the running timer by tapping the countdown.
   - **Concrete UX gain:** Removes 3 competing controls from the primary logging zone and starts the user's usual rest interval automatically.
3. **Hide `Export CSV` and `Duplicate Template` in toolbar overflow menu**
   - **Action:** `Hide` | **Risk:** `Safe`
   - **Where:** `WorkoutView.swift:41` (top-right navigation bar)
   - **Why it's safe:** Both actions remain reachable from the existing `•••` `Menu` on the same toolbar; neither is part of the set-logging loop.
   - **Concrete UX gain:** Stops rare post-workout actions from crowding the top bar and competing with `Finish`.

**4. Verify Before Cutting**
4. **Remove `RPE` toggle from set row**
   - **Action:** `Verify → Hide` | **Risk:** `Behavioral`
   - **Where:** `WorkoutView.swift:156` (trailing column of each set row)
   - **Why it's safe:** `set.rpe` is stored in SwiftData and read in `HistoryDetailView.swift:92`, so cutting the field would orphan history display. Confirm whether RPE is used on most sets or only by power users (if rare, move behind a per-exercise toggle in `•••`).
   - **Concrete UX gain:** Reclaims horizontal space on narrow phones so weight and reps inputs stop truncating.
