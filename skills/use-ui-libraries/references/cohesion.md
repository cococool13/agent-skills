# Cohesion & Restraint Gate

Never bolt motion, shaders, or visual effects onto an app because they look impressive in a demo. Every proposed component or animation must fit the product's personality, prove a concrete point, and earn its latency and complexity cost.

## 1. Classify the app's motion personality first

Before searching galleries or picking libraries, read the existing app and assign one primary tier:

| App type | Examples | Motion grammar | What fails the bar |
|---|---|---|---|
| **Daily productivity utility** | Linear, Raycast, developer tools, finance, dashboards | Silent keyboard paths, zero menu staggers, fast `ease-out` or critically damped springs (`ζ ≈ 0.9–1.0`, zero bounce), faster/softer exits (partial travel + subtle opacity/blur) | Bouncy springs, decorative hover trails, floating particles, scroll-reveal fades on data tables |
| **Expressive consumer app** | Media players, audio tools, Dynamic Island utilities, creative mobile apps | Direct-manipulation physics (velocity handoff, rubber-banding, shared-element morphs), tactile spatial springs (`ζ ≈ 0.65–0.85`) paired with critically damped optical fades (`ζ = 1.0`) and crisp haptics | Uninterruptible keyframes that block the next tap, slow theatrical transitions on routine tabs |
| **Editorial / marketing / launch** | Landing pages, product showcases, interactive storytelling | 90% calm/familiar structure + 10% memorable signature moment (scroll choreography, live interactive shader/canvas, morphing product demo) | Competing animations on every section, unreadable kinetic text, heavy WebGL blocking first interaction |

## 2. The four-question gate (every candidate must pass all four)

Run every candidate through all four questions before building a prototype. **Reject more than you keep.** On an open-ended "beef up the motion" pass, surface at most **2–4 high-leverage proposals** and explicitly list **3–5 rejected candidates** with the gate question that killed each one.

1. **Frequency — how often does a person trigger this?**
   - **100+ times/day** (keyboard shortcuts, command palette open/close, typing, high-frequency tab flips): **Reject. Zero animation.**
   - **Tens of times/day** (list clicks, filter toggles, hover states): Only ultra-fast, subtle feedback (`100–160ms`, e.g., press scale `0.97` or sliding active indicator). Never slow down the action.
   - **Occasional** (sheets, dialogs, toasts, drawers, onboarding steps, mode switches): Full craft budget (`150–350ms` or interruptible spring).
   - **Rare / emotional** (first run, completion, purchase, empty state, milestone): Where deliberate delight, haptics, subtle sound, or a signature shader earns its keep.

2. **Purpose — name the exact job this motion does**
   Must be one of these six — *"looks cool"* or *"feels more alive"* is an automatic reject:
   - **Feedback**: confirms input immediately (press scale, hold-to-confirm progress, tactile haptic/tick).
   - **Spatial continuity**: shows where UI came from or went (`transform-origin` at trigger, shared-element hero/morph, Dynamic Island expansion, sheet tracking finger).
   - **State legibility**: makes a transition readable instead of a flash (sliding segmented pill, morphing action button, rolling `NumberFlow` counter, smooth LLM stream).
   - **Bridging a jarring jump**: replaces layout teleportation (list insert/remove, expanding disclosure, collapsible header).
   - **Explanation**: shows how a feature works (interactive diagram, onboarding cue).
   - **Delight**: allowed *only* at the Rare frequency tier.

3. **Interruptibility & speed — does it respect the user's hands?**
   - Never start entrances from `scale(0)` — use `0.92–0.97` + `opacity: 0` with strong `ease-out` (`cubic-bezier(0.23, 1, 0.32, 1)`) or retargetable springs (`Wave`, `Motion`, SwiftUI `.snappy`/`.smooth`).
   - Direct gestures must track 1:1 with zero easing during drag, then hand off release velocity into a spring (WWDC18 Fluid Interfaces). Reversing mid-flight must retarget smoothly from the live position — never snap or lock input.
   - Sub-300ms for routine UI; sheets/drawers/toasts may run up to ~450ms only if interruptible.

4. **Cohesion & product fit — does it belong in *this* app?**
   - Matches existing surface language (no neon glass glows in a crisp neutral utility; no random bento cards or sparkles; honor project `DESIGN.md` / `BRAND.md`).
   - Shares one unified spring/easing token file (`Motion.swift` or CSS/TS motion tokens) instead of mixing five incompatible presets from five repos.
   - Assign explicit choreography roles when multiple elements move: one **Lead** (focal shift), subtle **Support** (smaller travel, non-uniform 30–60ms stagger), **Decoration** (opacity-only), and **Static** (anchored context).
   - Separates spatial springs (position/size/shape) from critically damped optical changes (opacity/color) so nothing flickers or overshoots.

## 3. High-leverage seams to audit on an open-ended request

When asked *"how can we beef up the motion / UI here?"*, sweep the real app for these high-signal gaps instead of inventing gimmicks:

- **Teleporting overlays & sheets**: instant conditional renders (`if showSheet` / `{open && ...}`) with no origin-aware entry, gesture drag, or velocity dismiss.
- **Flat state transitions**: segmented controls, tab bars, action buttons, counters, or live metrics that hard-swap text/bounds instead of morphing smoothly (`matchedGeometryEffect`, `layoutId`, `NumberFlow`, `Torph`/`TextMorph`).
- **Missing physical continuity across navigation**: thumbnail-to-lightbox, card-to-detail, or trigger-to-popover jumps that lose spatial origin (`Portal`, `ViewTransition`, `Transmission`, `@rhoe`).
- **Dead touch / press feel**: clickable rows, primary CTAs, sliders, or destructive actions with no immediate press feedback, hold-to-confirm, or haptic/micro-SFX confirmation.
- **Abrupt content/stream arrival**: jittery LLM token dumps, unbridged list insertions, or harsh scroll headers (`Streamdown`/`FluidStreamKit`, `AutoAnimate`, `Glur`/`Variablur` progressive header blur).

## 4. Implementation mechanics floor

Every surviving proposal must also meet the compositor, reduced-motion, hover-media, and completion-independence rules in [Motion](motion.md) (no layout thrashing, no SwiftUI full-tree invalidations per frame, never gate saves/navigation on animation callbacks).
