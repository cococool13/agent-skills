# Live In-Project Prototyping & Variant Switcher

When implementing motion, visual upgrades, or open-ended UI improvements, **prototype live inside the active project** so the user feels the real interaction on real data and tokens before committing to production code.

## Default mode: In-place on the real screen

- **Existing screen / component upgrade (default):** Render the prototype **in-place** on the actual live screen behind a temporary floating switcher comparing **Original** against **1–3 genuinely distinct, cohesive variants** (plus an optional **Replay** trigger and optional live spring tuner when dialing physics).
- **Brand-new screen or net-new component with no home yet (fallback):** Build an isolated sandbox route (`/prototypes/<slug>`) on web or a dedicated SwiftUI `#Preview` / debug sheet on Apple so you do not invent fake navigation chrome.

Every variant must diverge on a named axis (e.g., *Quiet Spring*, *Origin Morph*, *Tactile Glass*), use the project's real tokens and real data, and fully work — no dead buttons, no lorem ipsum, no thumbnails.

- **Multi-seam open-ended upgrades:** When an audit finds 2–4 seams across a screen or flow (e.g., sheet drag + tab indicator + press feel), package Variants A and B as **holistic cohesive passes** sharing one `Motion` token struct (e.g., *Original* vs. *Quiet Native* vs. *Fluid Gestural*), never a cartesian per-control toggle matrix.

## Hard rules for every prototype harness

1. **Original is always Variant 0 (in-place mode).** The user can flip back to the untouched baseline in one tap or keypress (`1`) to judge whether the upgrade actually earns its keep.
2. **Mount only the active variant — never CSS-hide or opacity-hide inactive takes.** Inactive variants must not leak duplicate IDs, focus traps, listeners, timers, or extra DOM wrappers that break flex/grid layout (`:nth-child`, sibling spacing). Key-remount on switch so entrance/spring state resets cleanly.
3. **Instant switching.** Flipping between variants is a 100+/session judgment action — the pill's active indicator may glide, but the variant swap itself is instant (0ms).
4. **Zero production bleed and zero collateral mutations.** Default prototypes to **zero new packages and zero edits to shared `components/ui/*` or `globals.css`** — isolate all prototype files under `_prototype/` or `#if DEBUG`. Every harness file, switcher overlay, keyboard hook, and tuner must be dead-code-eliminated in Release/Production builds (`process.env.NODE_ENV === "development"` / `import.meta.env.DEV` with dynamic `import()`, `#if DEBUG`, `if (__DEV__)` with conditional `require()`). If a trial package or tuner is required to feel real physics, list it in the handoff table and explicitly revert `package.json`/lockfiles/`Package.resolved`/`project.pbxproj` for any unchosen dependency on `keep` or `drop`.
5. **Clean teardown on decision.**
   - **`keep <variant>`**: Promote only the winning variant directly into production code using the project's conventions, **delete all prototype harness files, switcher props, temporary flags, and unused trial deps/lockfile changes**, and re-run build/tests.
   - **`riff <variant>`**: Keep the harness and generate 2–3 fresh takes branching off the chosen direction.
   - **`drop`**: Delete the harness and restore the untouched Original (including any trial lockfile/project edits) with zero leftover diff.

## Platform recipes

### Web (React / Next.js / Vite / Astro)

- **State & persistence:** Resolve active variant from URL `?v=original|a|b` (falling back to `sessionStorage`, then default). Keep SSR rendering deterministic (always render `original` on server or mount switcher client-only).
- **Zero-wrapper switching:** Render `{variant === 'original' ? <Original .../> : <VariantA .../>}` directly with a changing `key={`${variant}-${replayCount}`}` so no extra `<div>` disrupts layout. For multi-slot page experiments, consider `@iterbar/react`.
- **Floating switcher pill:** Fixed bottom-center (`top: 24px` if the component occupies the bottom edge, like toasts, docks, or bottom sheets), dark translucent glass (`rgba(10,10,10,0.82)`, `backdrop-filter: blur(12px)`, `z-index: 2147483647`), fixed neutral styling (never restyled with app brand colors so it clearly reads as harness chrome):
  - Buttons: `Original`, `<Variant A>`, `<Variant B>`, optional divider + `↻` Replay button.
  - Shortcuts (ignored inside inputs/textareas/contenteditable or with modifiers): `1–N` switch variants, `←`/`→` cycle, `R` replay, `H` hide/show pill.
- **Live physics tuning (optional):** For spring/shader feel where numbers matter, load `dialkit` or `tweakpane` via dynamic `import()` / `React.lazy` inside the dev guard (never a static top-level import) so stiffness/damping/blur can be dialed live without entering production bundles, then copy the winning constants into static code on promote.

### Apple Native (iOS / macOS SwiftUI & UIKit/AppKit)

- **Release safety (`#if DEBUG`):** Put all prototype stores, variants, and switcher views inside `#if DEBUG`. Expose any attachment via a `View` extension whose `#else` branch returns `self` unchanged so Release builds contain zero prototype symbols.
- **In-place switching:** Hold `@Observable final class PrototypeVariantStore` (`enum Variant: String, CaseIterable { case original, ... }` + `var replayID = UUID()`). Scope `.id("\(store.selected.rawValue)-\(store.replayID)")` tightly to the upgraded component subtree — **never** to the whole screen or `NavigationStack`, which would destroy scroll offset, active sheets, and navigation state on switch.
- **Non-occluding floating switcher:**
  - **iOS:** Attach a small dark-glass floating pill (`Original | Variant A | Variant B | ↻`) at the top or bottom safe area (or in a secondary pass-through `UIWindow` on the active `UIWindowScene` if prototyping `.sheet`/`.fullScreenCover` so sheets never cover the switcher). Toggle visibility with **device shake** or **two-finger double-tap**.
  - **macOS:** Attach a compact floating overlay pill or lightweight non-activating `NSPanel`, toggled via `⌘⇧P` so window chrome and toolbar layouts stay undistorted.
- **Xcode `#Preview` & live tuning:** For brand-new views or fast iteration, also provide a `#Preview` using the same `PrototypeVariantStore`. When fine-tuning springs or Metal shader uniforms without covering an iPhone screen, pair with `dialkit-ios` or `dialkit-macos` (`DialKitAgent` streams controls to a Mac companion panel).

### React Native / Expo

- Guard all prototype imports behind `if (__DEV__)` using conditional `require()` (never static top-level imports) so Metro tree-shakes the harness completely out of release bundles.
- Register variant toggles in `expo-dev-menu` (`registerDevMenuItems`) for shake / three-finger-press access, paired with an optional collapsible `__DEV__` floating pill and keyed remount (`key={variant + replayKey}`) so Reanimated shared values reset cleanly.

## Verification & handoff format

Before handing back to the user:
1. Run the real app (dev server, active simulator/device tools respecting local simulator-pool rules, or macOS app build).
2. Flip through **Original** and **every variant** yourself, trigger Replay and rapid-interrupt inputs, and check console/build logs for zero errors or layout shifts.
3. Capture visual proof when relevant (screenshots or short screen recording) and present a compact decision table:

| # | Variant | Axis & what changed | Source / reference | Cost (deps / complexity) | Tradeoff |
|---|---|---|---|---|---|
| 1 | Original | Current baseline | — | 0 | Baseline feel |
| 2 | `<Name>` | `<Exact change>` | `<Library or 60fps/lab ref>` | `<0 deps / +pkg>` | `<Honest downside>` |

Follow with **Rejected candidates** (from `cohesion.md`) and exact instructions to preview (URL / simulator screen / shortcut keys) plus the three commands: **`keep <name>`**, **`riff <name>`**, or **`drop`**. Stop and let the user choose.
