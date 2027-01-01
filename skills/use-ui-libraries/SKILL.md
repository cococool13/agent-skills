---
name: use-ui-libraries
description: "Find, vet, and live-prototype cohesive UI components, motion patterns, shaders, and craft libraries for Apple, web, and mobile from verified catalogs and live web, X, and 60fps.design discovery."
---

# Use UI libraries

Find high-craft UI libraries, motion patterns, shaders, and interaction studies, filter ruthlessly for cohesion and product fit, and **live-prototype** motion or visual upgrades inside the user's project so they can feel the result and choose what ships.

## 1. Start in the target & audit seams before searching

1. Inspect the owning app: framework, manifest (`package.json`, `Package.swift`, `.xcodeproj`, `build.gradle`), resolved versions, deployment target, design tokens (`DESIGN.md`, `BRAND.md`, CSS vars, `Motion.swift`), and one neighboring shipped screen.
2. For any motion, shader, or visual ask, **classify the app's personality first** (**Daily utility**, **Expressive consumer**, or **Editorial/marketing**) and audit real interaction seams using [Cohesion](references/cohesion.md) *before* browsing galleries or registries.
3. Route by request type:
   - **Targeted functional control** (*"add a date picker"*, *"add Sonner toasts"*): pick the best verified fit, check compatibility, integrate directly, and prove it.
   - **Targeted motion / visual craft** (*"give this tab bar a 60fps-style morph"*, *"add a Metal glass shader"*): vet via [Cohesion](references/cohesion.md), source references + libraries, and **live-prototype** in-place behind a variant switcher.
   - **Open-ended upgrade** (*"how can we beef up the motion?"*, *"make this screen feel 10x better"*): audit real screens, run a **Live Scour** ([Discovery](references/discovery.md)), cull through [Cohesion](references/cohesion.md), and **live-prototype** 1–2 holistic cohesive passes against Original.

## 2. Search across all three tiers + live scour

Run `scripts/find.py` from the skill folder (read-only; never installs anything):

```sh
python3 scripts/find.py drawer --project /path/to/app
python3 scripts/find.py morphing tab -p ios
python3 scripts/find.py motion 60fps -p ios -t lab
python3 scripts/find.py liquid glass shader -p ios --live
python3 scripts/find.py segmented filter -p react --live -n 5
```

- **Platforms (`-p`):** `react`, `vue`, `svelte`, `solid`, `angular`, `astro`, `web`, `ios`, `macos`, `rn`, `android`.
- **Tiers (`-t`):** `install` (verified packages & SDKs), `extract` (shadcn registries, single-file SwiftUI kits, open interaction repos), `lab` (motion galleries & craft labs like `60fps.design`, `21ar/open-ui`, `rauno.me/craft`, `emilkowal.ski`, `jakub.kr`, `selena.ink/craft`).
- **Proofs:** `✓` built/verified in isolation; `✗` failed; `?` unproven. Prove unlisted npm packages, live shadcn `@ns/item`, or `swift:owner/repo` first with `python3 scripts/verify.py --try <item>`.
- **Automatic Live Scour:** On open-ended *"beef up the motion/UI"* asks, niche effects, or weak local matches, follow [Discovery](references/discovery.md) to scour `60fps.design` (`/llms.txt`, `/shots/filter`, MCP or `21ar/open-ui` + `motion-lab` fallback), `--live` registries (`ui.shadcn.com/r/registries.json`, `MotionBook`), `webd`, `xapi`, `gh search repos`, and Stacks/Mobbin/Refero.

## 3. Gate & cull for cohesion

Apply the four-question gate in [Cohesion](references/cohesion.md) (Frequency, Purpose, Interruptibility & Speed, Cohesion & Fit) to every candidate:

- Never slap decorative motion, particles, glows, or mismatched springs onto functional UI.
- **Open-ended passes:** keep 2–4 high-leverage seams (bundled into 1–2 cohesive passes) and list **3–5 rejected candidates** with the gate rule that eliminated each.
- **Targeted asks:** compare 1–2 restrained variants against Original and note in one line why heavier options were skipped.
- Prefer **Keep** (restyle tokens) or **Extract** (lift a small technique onto existing primitives) over **Adopt** (add a package for substantial missing behavior). Check licenses and ask before paid, proprietary, GPL, or AGPL adoption in closed-source apps.

## 4. Live-prototype in the active project

For motion, shaders, tactile feedback, visual upgrades, or open-ended requests, follow [Prototype](references/prototype.md):

- **Default:** Prototype **in-place on the real screen** behind a floating **Original vs. Variants** switcher (holistic passes for multi-seam audits, real tokens and data). Fall back to an isolated sandbox (`/prototypes/<slug>` or SwiftUI `#Preview`) only for net-new screens/components.
- **Zero release bleed:** Default to zero new packages and zero edits to shared `components/ui/*` or `globals.css`. Guard all harness code behind dev flags (`NODE_ENV === "development"` / `import.meta.env.DEV` + dynamic `import()`, `#if DEBUG`, `if (__DEV__)` + `expo-dev-menu`). Mount only the active variant, scope remount keys so nav/scroll state survives, and optionally wire `dialkit` / `dialkit-ios` for live spring tuning.
- **Verify & pause for choice:** Exercise Original and every variant on the running app/simulator (including rapid interruption and reduced motion), show the Decision Table + Rejected candidates + preview instructions, and wait for **`keep <variant>`**, **`riff <variant>`**, or **`drop`**.

## 5. Integrate cleanly and prove it

On direct adoption or **`keep <variant>`**, follow [Adaptation](references/adapt.md) and [Motion](references/motion.md). Delete all prototype harness code, flags, and unused trial packages/lockfile edits on `keep` or `drop`. Verify on the real screen across sizes, interruption, and reduced motion, run project checks, and report changes, exact proof run, added dependencies, and anything unverified.
