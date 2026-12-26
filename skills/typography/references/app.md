# Apps

## iOS

- One `ViewModifier` per role: `@ScaledMetric(relativeTo:)` for the size, tracking scaled with it, and the role's line height. On iOS 26 use `.lineHeight(.exact(...))`; before it, `lineSpacing`.
- Pick `relativeTo` by role, since titles must grow more slowly than body.
- **Largest size:** rows of label plus control stack vertically when `dynamicTypeSize.isAccessibilitySize`. Pinned bars hold one button; everything else scrolls with the page, or it covers the content. Cap a size only for a system control that cannot wrap, and say why in the code.
- Custom digits set through a UIKit font descriptor ignore a view's `dynamicTypeSize` cap. Bake the alternate glyph into the font file with fontTools when its license allows it.
- Previews can pin a text size. If a screen does not grow in the largest-size shot, check the preview before the screen.
- Add or remove font and Swift files through the project's generator, then run its font tests.

## Android

- `sp` for text, `em` for tracking, `lineHeight` in `sp`. Turn off extra font padding. Test at font scale 2.0.

## Both

- After tightening spacing, zoom in on the last line above every pinned button. Content padding must be at least as tall as the fade there, or descenders fade out.
- Capture screens in batches of about 40 and check each contact sheet. If launches start failing on every build, the simulator is broken: restart the Mac instead of retrying.
