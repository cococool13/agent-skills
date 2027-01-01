---
name: use-ui-libraries
description: "Find, vet, and live-prototype cohesive UI components, motion patterns, shaders, and craft libraries for Apple, web, and mobile from verified catalogs and live web, X, and 60fps.design discovery."
---

# Use UI libraries

Find real, high-craft UI libraries, motion patterns, shaders, and interaction studies, filter ruthlessly for cohesion and product fit, and **live-prototype** motion or visual upgrades directly inside the user's project so they can feel the result and choose what ships.

## 1. Start in the target & audit seams before searching

1. Inspect the owning app or package: framework, manifest (`package.json`, `Package.swift`, `.xcodeproj`, `build.gradle`), resolved versions, deployment target, design tokens (`DESIGN.md`, `BRAND.md`, theme/CSS vars, `Motion.swift`), and one neighboring shipped screen.
2. For any motion, shader, or visual ask, **classify the app's personality first** (**Daily utility**, **Expressive consumer**, or **Editorial/marketing**) and audit real interaction seams using [Cohesion](references/cohesion.md) *before* browsing galleries or registries.
3. Route by request type:
   - **Targeted functional control** (e.g., *"add a date picker"*, *"add Sonner toasts"*): find the best verified fit, verify compatibility, integrate directly, and prove it.
   - **Targeted motion / visual craft** (e.g., *"give this tab bar a 60fps-style morph"*, *"add a Metal glass shader"*, *"add hold-to-confirm"*): vet through [Cohesion](references/cohesion.md), pull real references + libraries, and **live-prototype** in-place behind a variant switcher.
   - **Open-ended upgrade** (e.g., *"how can we beef up the motion?"*, *"make this screen feel 10x better"*): audit the real screens, run a **Live Scour** ([Discovery](references/discovery.md)), cull through the [Cohesion & Restraint Gate](references/cohesion.md), and **live-prototype** 1–2 holistic cohesive passes right inside the app against Original.

## 2. Search across all three tiers + live scour

Run `scripts/find.py` from the skill folder (read-only; never installs anything):

```sh
python3 scripts/find.py drawer --project /path/to/app
python3 scripts/find.py morphing tab -p ios
python3 scripts/find.py motion 60fps -p ios -t lab
python3 scripts/find.py liquid glass shader -p ios --live
python3 scripts/find.py segmented filter -p react --live -n 5
```

- **Platforms:** `react`, `vue`, `svelte`, `solid`, `angular`, `astro`, `web`, `ios`, `macos`, `rn`, `android`. Use `-p` for native targets or to override `package.json` inference.
- **Tiers (`-t`):** `install` (verified npm/SwiftPM/Expo/Gradle packages & SDKs), `extract` (shadcn registries, single-file SwiftUI kits, open interaction repos), `lab` (motion galleries & design-engineer craft studies like `60fps.design`, `21ar/open-ui`, `rauno.me/craft`, `emilkowal.ski`, `jakub.kr`, `selena.ink/craft`).
- **Proof lines:** `✓` compiled/built in a throwaway project with version, license, size and peers; `✗` failed and why; `?` unproven. Before adopting an unlisted npm package, shadcn item, or SwiftPM repo, prove it first: `python3 scripts/verify.py --try @motion-primitives/morphing-dialog` (supports npm, live shadcn `@ns/item`, or explicit `swift:owner/repo`).
- **Automatic Live Scour:** For open-ended *"beef up the motion/UI"* asks, niche effects, or weak local matches, immediately follow [Discovery](references/discovery.md) to scour `60fps.design` (`/llms.txt`, `/shots/filter`, MCP when connected, falling back to `21ar/open-ui` + `motion-lab`), `--live` registries (`ui.shadcn.com/r/registries.json`, `MotionBook`), `webd`, `xapi` (fresh indie drops on X), `gh search repos`, and Stacks/Mobbin/Refero.

## 3. Gate & cull candidates for cohesion

Apply the four-question gate in [Cohesion](references/cohesion.md) (Frequency, Purpose, Interruptibility & Speed, Cohesion & Fit) to every candidate you found:

- **Never slap decorative motion, particles, glows, or mismatched springs onto functional UI.**
- **Open-ended passes:** Keep at most 2–4 high-leverage seams (bundled into 1–2 cohesive passes) and explicitly list **3–5 rejected candidates** with the gate rule that eliminated each.
- **Targeted asks:** Compare 1–2 restrained, cohesive variants against Original and note in one line why heavier options were skipped.
- Decide whether to **Keep** the local control (restyle tokens), **Extract** a small technique/spring onto existing primitives, or **Adopt** a verified package when it solves real behavior. Check exact licenses and ask before paid, proprietary, GPL, or AGPL adoption in closed-source apps.

## 4. Live-prototype in the active project (try before you commit)

For motion, shaders, tactile feedback, visual upgrades, or open-ended requests, follow [Prototype](references/prototype.md):

- **Default: In-place on the real screen** behind a zero-production-bleed floating switcher comparing **Original** vs. **1–3 genuinely distinct, cohesive variants** (holistic passes for multi-seam audits; each diverging on a named axis using real project tokens and real data).
- **Fallback: Isolated sandbox** (`/prototypes/<slug>` or SwiftUI `#Preview`) only for brand-new screens or net-new components with no existing home.
- **Zero release bleed & no collateral edits:** Default prototypes to zero new packages and zero edits to shared `components/ui/*` or `globals.css`. Guard all harness code behind dev flags (`NODE_ENV === "development"` / `import.meta.env.DEV` with dynamic `import()`, `#if DEBUG` collapsing to `self` in Release, or `if (__DEV__)` + `expo-dev-menu`). Mount only the active variant, scope remount keys tightly so navigation/scroll state survives, and track any trial package for clean teardown.
- **Live physics tuning (optional):** Dynamically load `dialkit` (Web) or wire `#if DEBUG` `dialkit-ios` / `dialkit-macos` (SwiftUI) when spring/shader feel benefits from live dialing.
- **Show real proof & pause for the user's call:** Run the real app/simulator, exercise Original and every variant (including rapid interruption and reduced motion), capture visual proof when relevant, present the **Decision Table** + **Rejected candidates** + preview instructions, and stop for **`keep <variant>`**, **`riff <variant>`**, or **`drop`**.

## 5. Integrate cleanly and prove it

On direct adoption or when the user chooses **`keep <variant>`**:

- Follow [Adaptation](references/adapt.md) and [Motion](references/motion.md). Preserve the app's data flow, semantics, keyboard/focus contracts, localization, reduced-motion handling, and one unified motion token source.
- **Delete all prototype harness code, temporary flags, and unused trial packages/lockfile edits** on `keep` or `drop`, leaving zero leftover debug chrome.
- Exercise the real running screen at compact and large sizes, test interruption/reversal/reduced motion, run the project's build and tests, and report what changed, exact proof run, dependencies added, and anything unverified.
