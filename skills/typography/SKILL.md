---
name: typography
description: "Make an app or site's text world-class: one small type scale, clear hierarchy, spacing, line height, fonts, Dynamic Type, zero layout shift. For overall look use web-design-skills or app-design-skills."
---

# Typography

Change how text looks and loads. Never change copy or features. The standard is https://cuvii.dev/notes/typography/; read it once per session before judging anything, and follow the project's own brand rules where they name a font or color.

## 1. Measure before touching anything

1. Work on a branch. Screenshot every screen and page: 390 px and 1440 px wide on the web; default and largest Dynamic Type in an app. Keep them in `before/`.
2. Count the distinct rendered font sizes, not the ones in the CSS. That number is the headline result.
3. Squint test: turn each shot gray and blur it until words are unreadable. You must still be able to point at the title, then the main action. List each screen that fails and what is competing.

## 2. Set one scale

Read `references/scale.md` for starting values. Rules:

- **At most 8 web steps and 10 app roles.** A size that is not on the scale moves to the nearest step; it never becomes a new step.
- Each step owns its size, line height and tracking together. Bigger text gets tighter line height and tighter tracking, because gaps grow with size and headings fall apart.
- Name app styles by role (title, body, caption). Callers must not be able to pass a point size, or the scale leaks within a week.
- Neighbouring heading steps differ by at least 1.2×, or they look like a mistake. Text steps (14, 16, 18) may sit closer, but never put two of them side by side to show rank; use color or space.

## 3. Build hierarchy in this order

Stop at the first one that passes the squint test. Pulling every lever at once makes everything loud.

1. **Space.** Space above a heading is at least 2× the space below it, so it belongs to its own text.
2. **Size**, one step.
3. **Weight.** At most three weights per screen.
4. **Color.** Dim the secondary text before you brighten the primary.

Then remove divider lines that space has made redundant. Keep lines in tables.

Watch for status sentences ("This session has ended") styled as headings, and all-caps wide-tracked labels. Both outrank the thing they describe; make them body and sentence case.

## 4. Fit the text

- Body measure 45 to 65 characters. Balance headings (`text-wrap: balance`), use `pretty` for paragraphs, and keep pairs like "phone-free" together.
- Choose a font by x-height and how it reads at 14 to 17 px in a real screenshot. Never swap a font that already passes; it costs brand and bytes for nothing.
- Numbers that change or line up are tabular or mono.

## 5. Platform work

- **Web:** `references/web.md` for subsetting, preloads and layout shift.
- **iOS and Android:** `references/app.md` for scaling, largest-size layouts and font files.

## 6. Prove it

1. Reshoot everything into `after/` and run the squint test again. A shot of a home screen, an alert or a mid-animation frame does not count; check the contact sheet before trusting it.
2. Look at the main job on every screen at the largest text size. The key number and main button must both be visible.
3. Measure layout shift with fonts delayed by 400 ms. Target 0; report anything left and its cause.
4. Add one check to the project's gate that fails a size off the scale. Without it the old sizes come back.
5. Run the project's gate and tests.

Report the scale as a short table, rendered size counts before and after, a side-by-side of the five most improved screens, and every screen you could not check.
