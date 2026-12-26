# Web

- **Tokens:** `--fs-N`, `--lh-N`, `--ls-N` in one stylesheet. Always set all three together; a size without its line height is the usual cause of loose headings.
- **Subset:** `pyftsubset` with only the characters the pages use, plus the punctuation you type (curly quotes, dashes, arrows). Keep variable axes only if more than two weights ship. Put a version in the file name so caches never serve the old one, and keep the full set as a second `unicode-range` face for user-typed names.
- **Preload** only faces painted above the fold, usually one or two. Each extra preload delays the hero.
- **Layout shift:** give each webfont a fallback face with `size-adjust`, `ascent-override` and `descent-override`. If shift remains, it is rarely the font: look for prices, dates and promo rows that arrive from a request. Reserve their space or place them after everything they would push.
- Measure with a `PerformanceObserver` for `layout-shift`, `buffered: true`, at both widths and with fonts delayed.
- Line heights are unitless. Text sizes in `rem`, so the reader's browser setting still works.
