---
name: typography
description: "Make an app or site's text world-class: one small type scale, clear hierarchy, spacing, line height, fonts, Dynamic Type, zero layout shift. For overall look use web-design-skills or app-design-skills."
---

# Typography

Change how text looks and loads. Never change copy, features, or brand fonts. `S` is this skill's `scripts/` folder.

Work in three calls: measure, edit, look. Each extra round costs more than it finds.

## 1. Measure

In one call, print the styles and screens you will edit and run the measurement:

- **Web:** `node S/audit.mjs --out /tmp/type-NAME --base http://127.0.0.1:PORT --start "npm start"`. It starts the site, follows the home page's links and tabs (or takes paths; `"/>Settings"` opens `/` and clicks Settings), prints rendered sizes, broken rules (measure, line height, heading space, contrast, tabular digits, layout shift with slow fonts, 320 px, 150% text) and ready fallback faces, and writes readable sheets of every page at 390 and 1440. Do not read the scripts, write your own probes, or open the "before" sheets.
- **iOS:** `S/ios-shots.sh /tmp/type-NAME 'HomeView()' 'SettingsView()' -- Sources/*.swift` draws every screen at the default and largest text size on one sheet. If the app needs packages or an Xcode project, use its own previews or screenshot tests at both sizes. Skip the "before" sheet; the code shows the sizes.

## 2. Edit everything in one call

Patch the lines that change; do not retype whole files or add comments. In the same call, run the project's gate and the measurement again.

**Scale.** Every size moves to the nearest step; none becomes a new step. A step owns size, line height and tracking together. Name steps by role. Use only the steps the project needs.

| Web step | Size | Line | Tracking |
| --- | --- | --- | --- |
| caption, label, table head | 0.875rem | 1.45 | 0 |
| body, button, field | 1rem | 1.5 | 0 |
| lead, article text | 1.125rem | 1.55 | 0 |
| card title, h3 | 1.375rem | 1.3 | -0.015em |
| h2, price | clamp 1.75 to 2rem | 1.15 | -0.03em |
| page title | clamp 2.5 to 4rem | 1.04 | -0.04em |
| landing hero | clamp 3 to 6rem | 1 | -0.045em |

A condensed or serif display face needs half that tracking. Keep a hero that is already bigger or tighter; it is brand, not a stray.

| App role | Size | Weight | Line | Scales with |
| --- | --- | --- | --- | --- |
| display (a number that is the point) | 72 | medium | 1.0 | largeTitle |
| title | 32 | bold | 1.08 | largeTitle |
| headline | 22 | bold | 1.18 | title2 |
| body, button | 17 | regular, semibold | 1.35, 1.2 | body |
| note (any supporting sentence) | 15 | regular | 1.35 | subheadline |
| caption (status, legal) | 13 | regular | 1.35 | caption |

**Hierarchy.** Use the first lever that works, because pulling all of them makes everything loud: space, then size, then weight (3 per screen at most, and only weights the font ships), then dimmer secondary text at 4.5:1 or better.

- Space above a heading is at least 2x the space below it, or it floats between sections. Check adjacent margins and grid gaps, not only the heading's own.
- A status line, eyebrow or label never outranks the title: caption size, sentence case, no wide tracking.
- Labels sit close to their descriptions; groups sit apart. Remove dividers that space made redundant; keep them in tables.
- Prose is `max-width: 34em` (`65ch` runs to 80 characters in most faces), headings `text-wrap: balance`, paragraphs `pretty`. Numbers that change or line up are tabular; big standalone figures are not.
- Copy over a picture gets one soft shade behind the whole block, a blurred gradient in the picture's own dark color, until the smallest line reads. Keep the picture file.
- Articles sit in one centered column. On a phone, a table keeps every column in view: tighten its padding or wrap names, never an ID, amount or date.

**Web loading.** Paste the printed fallback faces (one per weight) and put each family after its web font in the stack. Preload only fonts painted above the fold. If shift remains, something arrives late: reserve its space with `min-height`, never with stand-in words.

**App.** One file holds a `ViewModifier` per role with `@ScaledMetric(relativeTo:)` for size, tracking and line spacing; views pass a role, never a number. At `dynamicTypeSize.isAccessibilitySize`, rows of label plus control stack, the screen scrolls, and one button stays pinned. Remove `lineLimit(1)` from labels. Leave 32 between groups and 4 to 8 inside one. A button label under 4.5:1 changes its own color, never the accent. Android: `sp` sizes, `em` tracking, font scale 2.0.

**Gate.** Copy `S/type-gate.mjs` into the project and add `node type-gate.mjs SCALE_FILE SOURCE_DIRS` to its test command. It fails on any raw size outside the scale (CSS, Tailwind, JSX, Swift, Compose) and is already tested, so do not plant strays.

## 3. Look

Open the sheets together. Point at the title, then the main action, on every screen; at the largest text size the key number and main button must both be readable. Fix what fails in one more edit that also reruns the measurement, then open only the sheets that changed. Stop when the list is clean or each leftover has a reason.

Report under 120 words: sizes before and after, the scale, layout shift, anything you could not check.
