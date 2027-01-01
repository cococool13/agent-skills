# Curated UI Component Library Catalog

Search with `scripts/find.py` or jump to a heading. Entries are leads. Check current support, exact package and item terms, required notices and the project's package manager before adoption. `scripts/verify.py` records what each install actually did in `verified.json`, and search prints it. After editing a row, run `verify.py <name>`. `MIT + CC` flags Commons Clause restrictions. Verify the exact item and attribution requirements.

---

## 1. Foundations & Unstyled Primitives

### Web (React / Next.js / Astro / Tailwind)

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [shadcn/ui](https://ui.shadcn.com) | React, Next, Vite, Astro | MIT | `npx shadcn@latest init` | Default copy-owned foundation on Radix or Base UI; full component set you restyle in place |
| [Base UI](https://base-ui.com) | React | MIT | `npm i @base-ui/react` | Accessible checkbox, combobox, dropdown menu, select, tabs, slider and tooltip with keyboard handling |
| [coss ui](https://coss.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @coss/<item>` | Production-tested Base UI copy-paste system from Cal.com (evolved from Origin UI, 529+ particles); great for dense SaaS and settings UI |
| [Radix UI](https://radix-ui.com) | React | MIT | `npm i radix-ui` | Unstyled dropdown menu, select, tabs, accordion, tooltip, popover, alert dialog and dialog for classic shadcn/ui |
| [React Aria](https://react-spectrum.adobe.com/react-aria/) | React | Apache-2.0 | `npm i react-aria-components` | Accessible combobox, listbox, date picker, calendar, table and drag interactions with internationalization |
| [Intent UI](https://intentui.com) | React, Tailwind | MIT | `npx shadcn@latest add @intentui/<item>` | Copy-owned React Aria + Tailwind component library with strong keyboard and screen-reader behavior |
| [HextaUI](https://hextaui.com) | React, Tailwind | MIT | `npx shadcn@latest add @hextaui/<item>` | Base UI shadcn components, hooks, and AI blocks with loading, error, and empty states baked in |
| [Ark UI](https://ark-ui.com) | React, Vue, Svelte, Solid | MIT | `npm i @ark-ui/react` | State-machine primitives including combobox, dialog, menu, tabs, date picker and slider |
| [Headless UI](https://headlessui.com) | React, Vue | MIT | `npm i @headlessui/react` | Unstyled combobox, dialog, menu and tabs |
| [Mantine](https://mantine.dev) | React | MIT | `npm i @mantine/core @mantine/hooks` | Full-featured batteries-included React library (100+ components + hooks) when not using Tailwind |
| [HeroUI](https://heroui.com) | React, Tailwind | Apache-2.0 | `npm i @heroui/react` | Polished Tailwind + React Aria component suite (formerly NextUI; don't use deprecated `@nextui-org/react`) |
| [Chakra UI](https://chakra-ui.com) | React | MIT | `npm i @chakra-ui/react` | Style-prop React component system (use if already in project) |
| [Material UI (MUI)](https://mui.com) | React | MIT (core) | `npm i @mui/material @emotion/react @emotion/styled` | Material Design for React (core only; avoid paid MUI X Pro/Premium unless licensed) |
| [Ant Design](https://ant.design) | React | MIT | `npm i antd` | Dense enterprise admin UI (use if already in project) |
| [Arc UI](https://uiarc.dev) | React, Tailwind | Free core + Pro | `npx shadcn@latest add @uiarc/<item>` | Agent-ready shadcn registry and MCP server: 125 free animated components and blocks (menus, fields, dialogs, tables) |
| [Wensity UI](https://ui.wensity.com) | React, Next, Tailwind | Check terms | Copy-paste | Premium animated components, primitives, blocks, templates, React email templates and a background studio |
| [Aceternity UI](https://ui.aceternity.com) | React, Next, Tailwind, Motion | Free + Pro | `npx shadcn@latest add @aceternity/<item>` | 200+ landing-page components, blocks and micro-interactions with an MCP registry |
| [UI Layouts](https://github.com/ui-layouts/uilayouts) | React, Tailwind, Motion | MIT | Copy-paste | Creative open-source components, effects, design tools and ready blocks |
| [Ruixen UI](https://ruixen.com) | React, Tailwind | Check terms | `npx shadcn@latest add <url>` | Marketing UI for shadcn plus free glassmorphism, gradient and shadow generators |
| [Fluid Functionalism](https://www.fluidfunctionalism.com) | React, Tailwind | Open source | `npx skills add mickadesign/fluid-functionalism` | Open-source shadcn foundations with fluid input and composer behavior |
| [UI SDK](https://ui-sdk.dev) | Any JS/TS | Apache-2.0 (beta) | `npm i @ui-sdk/core` | Vercel's headless behaviors for components: roving focus, typeahead, selection, popups, reorder and ARIA |
| [Effect UI](https://ui.effect.website) | Web, TypeScript | MIT (preview) | See docs | Effect + Elm-architecture frontend framework with explicit state transitions and agent DevTools |
| [Zag.js](https://zagjs.com) | React, Vue, Svelte, Solid | MIT | `npm i @zag-js/react` | Framework-agnostic finite-state-machine primitives for dialogs, menus, comboboxes and sliders |
| [Shadcn Space](https://github.com/shadcnspace/shadcnspace) | React, Tailwind | MIT | Copy-paste | Base UI + Radix components with bundled agent skills |

### Other Web Frameworks & Plain HTML/Tailwind

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [shadcn-svelte](https://shadcn-svelte.com) | Svelte / SvelteKit | MIT | `npx shadcn-svelte@latest init` | Default copy-owned component library for Svelte |
| [Bits UI](https://bits-ui.com) | Svelte | MIT | `npm i bits-ui` | Headless Svelte dialog, combobox, dropdown menu, select, accordion and tabs |
| [shadcn/ui Skeleton](https://ui.shadcn.com/docs/components/skeleton) | React | MIT | `npx shadcn@latest add skeleton` | Skeleton loading placeholder matching the final layout |
| [Skeleton UI toolkit](https://skeleton.dev) | Svelte, React | MIT | `npm i @skeletonlabs/skeleton` | Full Tailwind-powered UI toolkit |
| [shadcn-vue](https://www.shadcn-vue.com) | Vue / Nuxt | MIT | `npx shadcn-vue@latest init` | Default copy-owned component library for Vue |
| [Reka UI](https://reka-ui.com) | Vue | MIT | `npm i reka-ui` | Headless Vue combobox, dropdown menu, dialog for a side drawer, select and tabs |
| [Nuxt UI](https://ui.nuxt.com) | Nuxt / Vue | MIT | `npm i @nuxt/ui` | Official Nuxt component library built on Reka UI + Tailwind |
| [Kobalte](https://kobalte.dev) / [Solid UI](https://www.solid-ui.com) | SolidJS | MIT | `npm i @kobalte/core` | Accessible primitives and shadcn port for Solid |
| [Starlight](https://starlight.astro.build) | Astro | MIT | `npm create astro@latest -- --template starlight` | Documentation sites built on Astro |
| [daisyUI](https://daisyui.com) | Plain HTML + Tailwind | MIT | `npm i -D daisyui` | Default semantic component classes for framework-free HTML + Tailwind |
| [Preline](https://preline.co) | Plain HTML + Tailwind | MIT + Preline Fair Use | `npm i preline` | Open-source Tailwind UI components and JS plugins for static/HTML sites |
| [Flowbite](https://flowbite.com) | Plain HTML + Tailwind | MIT | `npm i flowbite` | Broad open-source Tailwind component set for plain HTML |
| [Melt UI](https://next.melt-ui.com) | Svelte | MIT | `npm i melt` | Svelte 5 rune-based uncoupled headless builders that attach directly to any element or motion wrapper |
| [corvu](https://corvu.dev) | SolidJS | MIT | `npm i corvu` | Unstyled, SSR-safe SolidJS primitives (drawer, resizable) with animation-presence awareness |
| [Starwind UI](https://starwind.dev) | Astro | MIT | Copy-paste | Astro-first source-owned accessible components with Tailwind v4 transitions |
| [Moonarc](https://moonarc.dev) | Astro | MIT | `npx astro add moonarc` | Zero-JS Astro components using `@starting-style`, CSS anchor positioning and scroll-snap markers |

### Native Apple, React Native & Android Foundations

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [SwiftUI](https://developer.apple.com/documentation/swiftui) | iOS, macOS, visionOS | Apple SDK | Built-in | Native swipe to delete, button, menu, toolbar, alert, dialog, list, picker, popover, pull to refresh, search, navigation and Dynamic Type |
| [AppKit](https://developer.apple.com/documentation/appkit) | macOS | Apple SDK | Built-in | Mac window, toolbar, menu, outline view, command palette composition with search and keyboard actions and responder chain |
| [UIKit](https://developer.apple.com/documentation/uikit) | iOS | Apple SDK | Built-in | Native collection view, diffable data source, gesture recognizers, haptics and navigation controller |
| [Luminare](https://github.com/mrkai77/Luminare) | macOS (SwiftUI) | BSD-3 | SwiftPM: `https://github.com/mrkai77/Luminare` | Translucent, native-feeling macOS settings and utility UI system (powers Loop) |
| [SwiftUIX](https://github.com/SwiftUIX/SwiftUIX) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/SwiftUIX/SwiftUIX` | Missing UIKit/AppKit extensions and components bridged cleanly to SwiftUI |
| [Expo UI](https://docs.expo.dev/versions/latest/sdk/ui/) | React Native / Expo | MIT | `npx expo install @expo/ui` | Real native SwiftUI and Jetpack Compose controls driven from React |
| [React Native Reusables](https://reactnativereusables.com) | React Native / Expo | MIT | `npx @react-native-reusables/cli@latest init` | Copy-owned shadcn/ui port for React Native + NativeWind |
| [gluestack-ui](https://gluestack.io) | React Native / Web | MIT | `npx gluestack-ui@latest init` | Copy-paste NativeWind components for cross-platform apps |
| [Tamagui](https://tamagui.dev) | React Native + Web | MIT | `npm i tamagui` | Universal UI kit + optimizing style compiler for shared web/native codebases |
| [Material 3 Compose](https://developer.android.com/develop/ui/compose/designsystems/material3) | Android (Compose) | Apache-2.0 | `androidx.compose.material3:material3` | Native buttons, slider, navigation, dialog, bottom sheet, snackbar, tabs and date picker |
| [PanelUI](https://panelui.dev) | React Native / Expo | Check terms | See install docs | 144 accessible typed Expo components styled with Tailwind and animated on the UI thread; runs in Expo Go |
| [ExpoKit](https://expokit.in) | React Native / Expo | MIT core + Pro | CLI copies source | 86 animated components, 13 full screens and 47 charts (`expo-charts`) you own |
| [NitroUI](https://nitro-ui.com) | iOS, Android (React) | Check repo | See docs | Margelo/Callstack framework rendering real UIKit and Android views from React on the UI thread (not React Native) |
| [expo-backdrop](https://github.com/rit3zh/expo-backdrop) | React Native / Expo | MIT | `npx expo install expo-backdrop` | Native blur, progressive blur and Gaussian blur views on public iOS and Android APIs; needs a dev build |
| [Hielo](https://github.com/laurasandoval/Hielo) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/laurasandoval/Hielo` | Keyboard utilities: live keyboard height and a Liquid Glass popover over the keyboard (uses private APIs) |
| [SwiftPieces](https://swiftpieces.com) | iOS (SwiftUI) | MIT + CC | `npx swiftpieces add <item>` | Shadcn-style single-file SwiftUI components with tuned springs, haptics, VoiceOver and MCP (`swiftpieces.com/docs/mcp`) |
| [ShipSwift](https://github.com/signerlabs/ShipSwift) | iOS (SwiftUI) | MIT | Copy-paste | Copy-paste SwiftUI animations, Metal shaders and charts extracted from shipped iOS apps with agent skills |
| [Swift Kit UI](https://github.com/adgan11/swift-kit-ui) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/adgan11/swift-kit-ui` | 55 single-file SwiftUI components with motion, haptics and Liquid Glass surfaces |
| [syxUI](https://syxui.dev) | iOS, macOS (SwiftUI) | Free w/ attribution | MCP (`https://syxui.dev/mcp`) or `llms.txt` | 700 zero-dependency SwiftUI & Flutter components with palette-injecting MCP `get_component` |
| [SkimUI](https://github.com/sunghyun-k/skim-ui-swift) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/sunghyun-k/skim-ui-swift` | Touch-feel SwiftUI fixes: instant `PressableButton` inside ScrollView and stretchy haptic `SteppedSlider` |
| [ZeroKit](https://github.com/OskarGroth/ZeroKit) | iOS, macOS (Metal) | MIT | SwiftPM: `https://github.com/OskarGroth/ZeroKit` | Direct-to-Metal 120 Hz macOS/iOS UI engine for custom optics and Liquid Glass |
| [Zeego](https://zeego.dev) | React Native / Expo, Web | MIT | `npm i zeego` | Unstyled native iOS/Android context and dropdown menus on mobile, Radix UI on web |
| [Expo GlassEffect](https://docs.expo.dev/versions/latest/sdk/glass-effect) | React Native / Expo | MIT | `npx expo install expo-glass-effect` | First-party iOS 26+ Liquid Glass `GlassView` and `GlassContainer` with safe fallback |
| [Expo BlurView](https://docs.expo.dev/versions/latest/sdk/blur-view) | React Native / Expo | MIT | `npx expo install expo-blur` | Cross-platform native blur views for translucent headers, tab bars and glass fallbacks |
| [Expo Symbols](https://docs.expo.dev/versions/latest/sdk/symbols) | React Native / Expo | MIT | `npx expo install expo-symbols` | Genuine SF Symbols on iOS/tvOS and Material Symbols on Android/Web |
| [Compose Unstyled](https://composeunstyled.com) | Android (Compose) | MIT | Gradle (`com.composables:composeunstyled`) | Headless accessible Compose Multiplatform primitives without Material visual lock-in |
| [Mochi Compose](https://github.com/feice11/mochi-compose) | Android (Compose) | Apache-2.0 | Gradle (`io.github.feice11:mochi-compose`) | G2-continuous corners, iOS-caliber springs and wallpaper-tinted Liquid Glass for Compose |

---

## 2. Buttons & Micro-Interactions

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [shadcn/ui Button](https://ui.shadcn.com/docs/components/button) | React, Tailwind | MIT | `npx shadcn@latest add button` | Default accessible button and button-group foundation to restyle with project tokens |
| [beui.dev](https://beui.dev) | React, Next, Tailwind | MIT (public registry) | `npx shadcn@latest add @beui/<item>` | Bespoke, craft-heavy animated buttons and tactile micro-interactions |
| [coss ui](https://coss.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @coss/button` | Crisp Base UI buttons, toggle groups, and action bars for SaaS |
| [SureUI](https://sureui.com) | React, Tailwind | MIT | `npx shadcn@latest add @sureui/<item>` | Destructive-action confirmation controls: undo, hold-to-confirm, type-to-confirm |
| [SmoothUI](https://smoothui.dev) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @smoothui/<item>` | Spring-tuned interactive buttons, switches, and stateful pills |
| [Hairline UI](https://hairlineui.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @hairline/<item>` | Zero-dependency single-file morphing state controls |
| [Magic UI](https://magicui.design) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @magicui/<item>` | Shimmer, magnetic, and pulsing CTA buttons for marketing pages |
| [Rare UI](https://rareui.com) | React, Tailwind, Motion | MIT + CC (attribution req.) | `npx shadcn@latest add https://rareui.com/r/<item>.json` | Distinct reaction bars, liquid/tactile buttons, and playful micro-interactions |
| [Animate UI](https://animate-ui.com) | React, Tailwind, Motion | MIT + CC | `npx shadcn@latest add @animate-ui/<item>` | Physics-tuned animated buttons, checkboxes, and switches |
| [Pow](https://github.com/EmergeTools/Pow) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/EmergeTools/Pow` | Delightful SwiftUI button/change effects and transitions (`.changeEffect`, `.transition`) |
| [Bencho](https://bencho.dev) | React | Check terms | Copy-paste | Interactive React components and micro-interactions (charts, drag planners, chips, reveals) for agents |
| [UX With Motion](https://www.uxwithmotion.com) | React, Next, Figma | Check terms | Copy code or paste to Figma | Animated inputs, buttons, tabs and micro-interactions with matching Figma components |
| [Cue](https://www.cuedesign.space) | React | Check terms | Copy code or prompt | Showpiece animated cards, orbs, dashboards and AI widgets for AI-built apps |
| [Cursify](https://github.com/ui-layouts/cursify) | React, Next | No license declared | Copy-paste | Custom cursor animation effects |
| [Peel UI](https://github.com/killersumit/peel-ui) | React, Tailwind, Motion | MIT | Copy-paste | 22 machined-hardware 120fps controls: slide-to-confirm, shortcut teacher, privacy shutter, morphing share island |
| [uibrik](https://uibrik.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @uibrik/<item>` | 159 nuanced state-transition components (Disabled Reason, Consequence Button, Smart Paste, Fold Toolbar) with MCP |
| [microinteractions.dev](https://microinteractions.dev) | React, Tailwind, CSS | MIT | `npx shadcn@latest add https://microinteractions.dev/r/hold-confirm.json` | Slow-motion timing studies paired with one-command shadcn micro-interactions |
| [React MotionKit](https://reactmotionkit.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @motionkit/<item>` | Product-UI animated shadcn controls (settings, tables, overlays) honoring theme tokens and motion temperament |
| [Amicro](https://amicro.dev) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @amicro/<item>` | 170+ micro-interactions, physics loaders, 3D Cover Flow carousels and arc spreads |
| [Skiper UI](https://skiper-ui.com) | React, Tailwind, Motion, GSAP | Free w/ attribution + Pro | `npx shadcn@latest add @skiper-ui/<item>` | 106+ Devouring-Details-inspired single-file Motion and GSAP micro-interactions |
| [unlumen UI](https://ui.unlumen.com) | React, Tailwind, Motion | Freemium | `npx shadcn@latest add @unlumen-ui/<item>` | Restrained motion navs, Dia text reveal, floating tooltips and smart animate text |
| [Rhoe](https://rhoe.syadah.my.id) | React, Tailwind | MIT | `npx shadcn@latest add @rhoe/<item>` | Spatial morphing controls where triggers physically expand into their dialogs, menus or toasts |
| [Easeout](https://www.easeoutstudio.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @easeout/<item>` | Hand-tuned interaction studies: magnetic dock, curved wall, spring slider, talking OTP input |
| [Tactile UI](https://tactileui.dev) | Web, React, Vue, Svelte | MIT | Copy-paste | Physical hardware behaviors via shadcn (`@tactile/<item>`): carry-mechanics odometer, liquid compass, pull-cord, machined plates |
| [Bevel](https://bevel-ui.vercel.app) | React, Tailwind | MIT | `npx shadcn@latest add @bevel/<item>` | Base UI skeuomorphic switches, annunciator panels, motorized faders and split-flap boards |
| [uistax](https://uistax.com/demos/parts) | React, Tailwind | Open source | `npx shadcn@latest add @uistax/<item>` | Zero-dependency single-file physical material controls (pour, tear, knit, seal, zip) |
| [Frame12](https://frame12.dev) | React, Tailwind | Open source | `npx shadcn@latest add @frame12/<item>` | 12fps stepped animation grammar (`use-on-twos`, `use-tempo`) and ink-framed panels |
| [GodUI](https://github.com/LucasBassetti/godui) | React, Tailwind, Motion | MIT | Copy-paste | Drop-in GPU-composited animated replacements for shadcn/ui with identical props |
| [interior](https://github.com/ddoemonn/interior) | React, Motion | MIT | Copy-paste or MCP | Zero-package single-file micro-interactions tuned for the half-second after a click |
| [apparat/ui](https://github.com/tommyjepsen/apparat-ui) | React, Tailwind, Motion | MIT | Copy-paste | Precision creative-tool sliders, horizontal scrub-to-drag numbers and dials |
| [dial-ui](https://github.com/trungtien-org/dial-ui) | React, Tailwind | MIT | Copy-paste | 118 Base UI rotary knobs, detent faders, directional lighting and Web Audio acoustics |
| [loading.dev](https://loading.dev) | React, Vue, Svelte, Astro | MIT | `npm i loading-dev` | Finely tuned multi-framework micro-loaders with reduced-motion and duration caps |
| [Dot Matrix](https://dotmatrix.zzzzshawn.cloud) | React, Tailwind | Open source | `npx shadcn@latest add @dotmatrix/<item>` | 55+ geometric dot-matrix loaders (CRT Glide, Helix Core, Braille Beat) with playground |
| [Drawesome](https://benji.org/drawesome) | React | MIT | `npm i drawesome` | Morphing annotation toolbar by Benji Taylor with zero extra dependencies |
| [react-rewards](https://github.com/thedevelobear/react-rewards) | React, Web | MIT | `npm i react-rewards` | WebGL2/Canvas celebratory micro-interaction bursts (rare delight moments only) |
| [HoldToConfirmButton](https://github.com/NiloufarRabiee/swiftui-hold-to-confirm-button) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/NiloufarRabiee/swiftui-hold-to-confirm-button` | Zero-dependency SwiftUI hold-to-confirm button with smooth progress, cancel and haptics |
| [CompactSlider](https://github.com/buh/CompactSlider) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/buh/CompactSlider` | Apple Photos/Camera-grade linear, moving-scale, 2D grid and polar SwiftUI sliders |
| [PrecisionJogDial](https://github.com/mochitamago/PrecisionJogDial) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/mochitamago/PrecisionJogDial` | 3-ring rotary jog dial with spring magnifying lens and crisp rotational haptics |
| [PrecisionLevelSlider](https://github.com/FluidGroup/PrecisionLevelSlider) | iOS (SwiftUI/UIKit) | MIT | SwiftPM: `https://github.com/FluidGroup/PrecisionLevelSlider` | Headless Photos-editing-style reel slider with smooth physics and haptic ticks |
| [swiftui-ring-slider](https://github.com/FluidGroup/swiftui-ring-slider) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/FluidGroup/swiftui-ring-slider` | Infinite circular dial with momentum deceleration and haptic ticks |
| [Matrix (matrix-swift)](https://github.com/mana-am/matrix-swift) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/mana-am/matrix-swift` | 100+ deterministic dot-grid loaders for AI thinking and tool-activity states |
| [SymbolIndicator](https://github.com/Livsy90/SymbolIndicator) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/Livsy90/SymbolIndicator` | SF Symbol loading indicators adapting to ControlSize, Dynamic Type and Reduce Motion |

---

## 3. Inputs, Forms, OTP & Pickers

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [shadcn/ui Field & Inputs](https://ui.shadcn.com/docs/components/field) | React, Tailwind | MIT | `npx shadcn@latest add field input select combobox` | Standard accessible forms, selects, comboboxes, checkboxes, sliders, and validation |
| [coss ui](https://coss.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @coss/field` | Clean Base UI number fields, autocomplete, selects, and form layouts |
| [input-otp](https://input-otp.rodz.dev) | React | MIT | `npm i input-otp` | Accessible one-time password / verification code inputs with paste and SMS autofill |
| [Dice UI](https://www.diceui.com) | React, Tailwind | MIT | `npx shadcn@latest add @diceui/<item>` | Accessible complex inputs: file upload, tags input, combobox, mention, color picker |
| [Kibo UI](https://www.kibo-ui.com) | React, Tailwind | MIT | `npx shadcn@latest add @kibo-ui/<item>` | Composable shadcn dropzones, color pickers, pill selectors, and date ranges |
| [React DayPicker](https://daypicker.dev) | React | MIT | `npm i react-daypicker` | Accessible date and date-range picker powering shadcn Calendar |
| [Leva](https://github.com/pmndrs/leva) | React | MIT | `npm i leva` | Customizable parameter control panels and inspector GUIs (great for shader/creative tools) |
| [SwiftUI Form / Picker](https://developer.apple.com/documentation/swiftui/form) | iOS, macOS (SwiftUI) | Apple SDK | Built-in | Native segmented control, forms, toggles, steppers, pickers, and color/date pickers |
| [KeyboardShortcuts](https://github.com/sindresorhus/KeyboardShortcuts) | macOS (SwiftUI/AppKit) | MIT | SwiftPM: `https://github.com/sindresorhus/KeyboardShortcuts` | User-customizable global hotkey recorder input for macOS apps |
| [Amplo Fill Picker](https://github.com/TheAleSch/amplo-picker) | React, Tailwind | MIT | Copy-paste | OKLCH-native, Display-P3-aware color and gradient picker with contrast and gamut cutoffs |
| [react-colorful](https://github.com/omgovich/react-colorful) | React | MIT | `npm i react-colorful` | 3.1 kB zero-dependency color picker supporting HEX, RGB, HSL, OKLCH and OKLab |
| [OpenStatus Time Picker](https://github.com/openstatusHQ/time-picker) | React, Tailwind | MIT | Copy-paste | Keyboard-first arrow-stepping TimePickerInput for shadcn/ui |
| [a-good-date-picker](https://github.com/gulipad/a-good-date-picker) | React, Tailwind | MIT | Copy-paste | Natural-language (`chrono-node`) + `react-day-picker` calendar recipe for shadcn |
| [UploadCN](https://uploadcn.dev) | React, Tailwind | MIT | `npx shadcn@latest add @uploadcn/<item>` | Morphing progress upload button, folder-open-on-drag and animated upload queue |
| [WheelPicker](https://github.com/tokiensis/WheelPicker) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/tokiensis/WheelPicker` | Pure-SwiftUI circular, finite and infinite wheel picker working cleanly on macOS and iOS |
| [SwiftUI-Color-Kit](https://github.com/kieranb662/SwiftUI-Color-Kit) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/kieranb662/SwiftUI-Color-Kit` | Composable SwiftUI color and gradient pickers (RGB, HSB, CMYK, linear/radial/angular) |

---

## 4. Navigation, Sidebars, Tabs & Command Palettes

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [cmdk](https://cmdk.paco.me) | React | MIT | `npm i cmdk` | Fast, composable ⌘K command menus and searchable action palettes |
| [shadcn/ui Sidebar & Nav](https://ui.shadcn.com/docs/components/sidebar) | React, Tailwind | MIT | `npx shadcn@latest add sidebar tabs breadcrumb navigation-menu` | Collapsible app sidebars, tabs, breadcrumbs, and menubars |
| [coss ui](https://coss.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @coss/tabs` | Base UI tabs, menus, and app navigation primitives |
| [Motion Primitives](https://www.motion-primitives.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @motion-primitives/<item>` | Animated tabs, sliding dock, and layout-animated nav indicators |
| [beui.dev](https://beui.dev) | React, Tailwind, Motion | MIT (public registry) | `npx shadcn@latest add @beui/<item>` | Animated floating navs, docks, and tab switchers |
| [Rare UI](https://rareui.com) | React, Tailwind, Motion | MIT + CC (attribution req.) | `npx shadcn@latest add https://rareui.com/r/<item>.json` | Specialized animated sidebars and dynamic navigation bars |
| [SwiftUI NavigationStack / SplitView](https://developer.apple.com/documentation/swiftui/navigationsplitview) | iOS, macOS | Apple SDK | Built-in | Native sidebars, tab bars, `.searchable`, and toolbars |
| [MacControlCenterUI](https://github.com/orchetect/MacControlCenterUI) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/orchetect/MacControlCenterUI` | Native macOS Control Center-style menu bar dropdowns, toggles, and sliders |
| [FluidMenuBarExtra](https://github.com/wadetregaskis/FluidMenuBarExtra) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/wadetregaskis/FluidMenuBarExtra` | Active fork of NSWindow-backed MenuBarExtra with animated resizing, persistent highlight and smooth dismiss |
| [MenuBarExtraAccess](https://github.com/orchetect/MenuBarExtraAccess) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/orchetect/MenuBarExtraAccess` | Programmatic open/close state and `NSStatusItem` access for `MenuBarExtra` |
| [Settings](https://github.com/sindresorhus/Settings) | macOS (AppKit/SwiftUI) | MIT | SwiftPM: `https://github.com/sindresorhus/Settings` | Multi-pane native macOS Settings window with toolbar tabs |
| [SettingsAccess](https://github.com/orchetect/SettingsAccess) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/orchetect/SettingsAccess` | Open the SwiftUI `Settings` scene cleanly from menu bar extras and non-view contexts |
| [kbar](https://github.com/timc1/kbar) | React | MIT | `npm i kbar` | Extensible hierarchical Cmd+K command palette for keyboard-first navigation |
| [ninja-keys](https://github.com/ssleptsov/ninja-keys) | Any web | MIT | `npm i ninja-keys` | Framework-agnostic custom-element command palette and keyboard shortcut menu |
| [TanStack Hotkeys](https://tanstack.com/hotkeys) | React, Vue, Svelte, Solid, Web | MIT | `npm i @tanstack/hotkeys` | Type-safe scoped hotkey manager, shortcut recorder and cheatsheet helpers |
| [tinykeys](https://github.com/jamiebuilds/tinykeys) | Any JS/TS | MIT | `npm i tinykeys` | Ultra-minimal (~650 B) keybinding primitive with `$mod` Mac/Windows normalization |
| [react-hotkeys-hook](https://github.com/JohannesKlauss/react-hotkeys-hook) | React | MIT | `npm i react-hotkeys-hook` | Declarative component-scoped keyboard shortcut hook (`useHotkeys`) |
| [Dockview](https://github.com/dockview/dockview) | React, Vue, Angular, Web | MIT | `npm i dockview-react` | Zero-dependency IDE-grade splitviews, draggable tab groups and floating popout panels |
| [DynamicNotchKit](https://github.com/MrKai77/DynamicNotchKit) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/MrKai77/DynamicNotchKit` | Hosts SwiftUI views inside MacBook notch windows with automatic floating fallback |
| [NotchKit](https://github.com/duongductrong/NotchKit) | macOS (SwiftUI/AppKit) | MIT | SwiftPM: `https://github.com/duongductrong/NotchKit` | Turns the MacBook notch into a single-shape morphing Dynamic Island in SwiftUI |
| [OpenNook](https://github.com/twinkling-reality/opennook) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/twinkling-reality/opennook` | Open-source macOS notch app framework with hover-expand, frosted backdrop and hotkeys |
| [Bonsplit](https://github.com/almonk/bonsplit) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/almonk/bonsplit` | Native macOS 120fps tab bar and split-pane engine with keyboard pane navigation |
| [PopupWindow](https://github.com/StefKors/PopupWindow) | macOS (SwiftUI/AppKit) | MIT | SwiftPM: `https://github.com/StefKors/PopupWindow` | Borderless NSPanel package for command palettes, inspectors and anchored hover cards |
| [FloatingPanel (macOS)](https://github.com/disc0infern0/FloatingPanel) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/disc0infern0/FloatingPanel` | Movable, resizable NSPanel utility windows via `.floatingPanel()` SwiftUI modifier |
| [AnimatedTabBar](https://github.com/exyte/AnimatedTabBar) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/exyte/AnimatedTabBar` | Pure SwiftUI custom tab bar with fluid indicator animations |
| [FloatingTabBar](https://github.com/AndreyAslanov/FloatingTabBar) | iOS (SwiftUI) | MIT | Copy-paste | Draggable floating iOS tab capsule preserving exact finger grab offset |
| [LiquidGlassTabBars](https://github.com/mikonyaa/LiquidGlassTabBars) | iOS, macOS (SwiftUI) | MIT | Copy-paste | Native, floating glass capsule and morphing interactive Liquid Glass SwiftUI tab bars |
| [React Native Bottom Tabs](https://github.com/callstack/react-native-bottom-tabs) | React Native / Expo | MIT | `npm i react-native-bottom-tabs` | Genuine SwiftUI TabView and Android bottom navigation inheriting system Liquid Glass |
| [expo-glass-tabs](https://github.com/davidmokos/expo-glass-tabs) | React Native / Expo | MIT | `npm i expo-glass-tabs` | Floating liquid-glass Expo Router tab bar with scroll minimize and 1:1 finger tracking |
| [Meniscus](https://github.com/zainbits/meniscus) | Android (Compose) | Apache-2.0 | Gradle (`io.github.zainbits:meniscus`) | Analytic AGSL SDF liquid pinch-off navigation bar with 500 Hz springs |

---

## 5. Dialogs, Drawers, Popovers & Sheets

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Base UI Dialog & Popover](https://base-ui.com/react/components/dialog) | React | MIT | `npm i @base-ui/react` | Accessible modals, alert dialogs, popovers, and tooltips with proper focus trapping |
| [Base UI Drawer](https://base-ui.com/react/components/drawer) | React | MIT | `@base-ui/react` | Swipeable drawer or bottom sheet in a Base UI project. Check installed exports and snap points |
| [Vaul](https://vaul.emilkowal.ski) | React | MIT | `npm i vaul` | Tactile mobile bottom sheets and snap-point drawers with iOS-like drag physics (unmaintained; also consider Base UI Drawer, scrollsheet or Silk) |
| [scrollsheet](https://scrollsheet.dev) | React | MIT | `npm i scrollsheet` | Zero-dependency maintained Vaul replacement with Sheet primitive and Drawer compatibility layer |
| [Silk](https://silkhq.com) | React | Free non-commercial / Paid | `npm i @silk-hq/components` | CSS Scroll Snap bottom sheets, drawers and lightboxes with true native scroll momentum |
| [CSS Anchor Positioning Polyfill](https://github.com/oddbird/css-anchor-positioning) | Any web | MIT | `npm i @oddbird/css-anchor-positioning` | Spec-faithful OddBird polyfill for native CSS `anchor()` and `position-area` popovers |
| [shadcn/ui Dialog & Sheet](https://ui.shadcn.com/docs/components/dialog) | React, Tailwind | MIT | `npx shadcn@latest add button dialog sheet drawer popover` | Ready-to-restyle dialogs, side sheets, popovers, and Vaul drawers |
| [Motion Primitives](https://www.motion-primitives.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @motion-primitives/morphing-dialog` | Shared element transitions for morphing dialogs and expanding popovers |
| [SwiftUI `.sheet` / `.inspector`](https://developer.apple.com/documentation/swiftui/view/sheet(ispresented:ondismiss:content:)) | iOS, macOS | Apple SDK | Built-in | Native bottom sheets, detents, popovers, alerts, and macOS/iPadOS inspectors |
| [Transmission](https://github.com/nathantannar4/Transmission) | iOS (SwiftUI) | BSD-2 | SwiftPM: `https://github.com/nathantannar4/Transmission` | Custom SwiftUI sheet presentations, card transitions, and interactive dismissals |
| [Popovers](https://github.com/aheze/Popovers) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/aheze/Popovers` | Customizable SwiftUI popovers and anchored menus when native `.popover` is too rigid |
| [Mijick Popups](https://github.com/Mijick/Popups) | iOS (SwiftUI) | Apache-2.0 | SwiftPM: `https://github.com/Mijick/Popups` | Centralized SwiftUI stack for resizable bottom sheets, popovers, banners and alerts |
| [FloatingPanel (iOS)](https://github.com/scenee/FloatingPanel) | iOS (UIKit/SwiftUI) | MIT | SwiftPM: `https://github.com/scenee/FloatingPanel` | Apple Maps-grade floating sheet with numeric spring physics, magnetic detents and scroll tracking |
| [BottomSheet (SwiftUI)](https://github.com/lucaszischka/BottomSheet) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/lucaszischka/BottomSheet` | Multi-detent SwiftUI sheet whose layout frame resizes with each detent state |
| [AnchoredPopup](https://github.com/exyte/AnchoredPopup) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/exyte/AnchoredPopup` | Grows interactive cards or menus directly out of a trigger view's `UnitPoint` |
| [FullScreenCover](https://github.com/wiedem/fullscreen-cover) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/wiedem/fullscreen-cover` | Custom SwiftUI spring transitions and async presentation phase tracking for `.fullScreenCover` |
| [React Native TrueSheet](https://github.com/lodev09/react-native-true-sheet) | React Native / Expo | MIT | `npm i @lodev09/react-native-true-sheet` | Fabric-native bottom sheet with automatic keyboard handling and iOS 26 Liquid Glass detents |
| [Better Sheet](https://github.com/andrew-levy/better-sheet) | Android (Compose) | Apache-2.0 | Gradle (`com.github.andrew-levy:better-sheet`) | Foundation Compose bottom sheet with named detents, keyboard expansion and stacked trays |

---

## 6. Toasts, Alerts & Notifications

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Sonner](https://sonner.emilkowal.ski) | React | MIT | `npm i sonner` | Default web toast library: stacked, swipeable, promise-aware, zero boilerplate |
| [coss ui Toast](https://coss.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @coss/toast` | Base UI-native anchored and stacked toasts |
| [beui.dev](https://beui.dev) | React, Tailwind, Motion | MIT (public registry) | `npx shadcn@latest add @beui/animated-toast-stack` | Custom animated toast stacks and dynamic-island-style status pills |
| [PopupView](https://github.com/exyte/PopupView) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/exyte/PopupView` | Customizable SwiftUI toasts, floating banners, and non-blocking overlays |
| [Toast (jaywcjlove)](https://github.com/jaywcjlove/Toast) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/jaywcjlove/Toast` | Lightweight macOS/iOS SwiftUI toast notifications |
| [TipKit](https://developer.apple.com/documentation/tipkit) | iOS, macOS (SwiftUI) | Apple SDK | Built-in (`import TipKit`) | Native contextual onboarding tips and feature discovery popovers |
| [islandcn](https://github.com/opencoredev/islandcn) | React, Tailwind | Open source | `npx shadcn@latest add https://islandcn.dev/r/island-core.json` | Dynamic Island-style live activity notification for uploads, timers, calls and recordings |
| [Sileo](https://github.com/hiaaryan/sileo) | React | MIT | `npm i sileo` | Opinionated physics-based React toast pills using gooey SVG morphing and springs |
| [Ding](https://github.com/YusufCeng1z/ding) | React, Vue, Svelte, Web | MIT | Copy-paste | Single spring-morphing toast replacing stacked toast boilerplate |
| [SPIndicator](https://github.com/ivanvorobei/SPIndicator) | iOS (UIKit/SwiftUI) | MIT | SwiftPM: `https://github.com/ivanvorobei/SPIndicator` | Native iOS silent-mode pill HUD with spring presentation, drag dismissal and haptics |
| [MacToast](https://github.com/tisfeng/MacToast) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/tisfeng/MacToast` | Zero-dependency non-activating NSPanel click-through toast and compact cursor HUD |
| [Burnt](https://github.com/nandorojo/burnt) | React Native / Expo, Web | MIT | `npm i burnt` | Native iOS SPIndicator/AlertKit toasts and alerts rendering cleanly above native modals |
| [Sonner Native](https://github.com/gunnartorfis/sonner-native-toasts) | React Native / Expo | MIT | `npm i sonner-native` | Reanimated + Gesture Handler port of Sonner with swipe dismissal and stacked springs |

---

## 7. Cards & Surfaces

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [shadcn/ui Card](https://ui.shadcn.com/docs/components/card) | React, Tailwind | MIT | `npx shadcn@latest add card` | Minimal structural card primitive to restyle with project borders, surfaces, and type |
| [coss ui](https://coss.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @coss/card` | Restrained, well-proportioned SaaS cards and frames |
| [Cult UI](https://www.cult-ui.com) | React, Tailwind, Motion | MIT (open registry) | `npx shadcn@latest add @cult-ui/<item>` | Tastefully animated expanding cards, texture cards, and product showcases |
| [Luxe UI](https://luxeui.com) | React, Tailwind | MIT | `npx shadcn@latest add <url>` | Small, restrained visual treatments and interactive card details |
| [Kokonut UI](https://kokonutui.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @kokonutui/<item>` | Clean animated cards, stacked decks, and interactive preview blocks |
| [Magic UI](https://magicui.design) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @magicui/<item>` | Animated beam cards, border treatments, and spotlight surfaces |
| [Rare UI](https://rareui.com) | React, Tailwind, Motion | MIT + CC (attribution req.) | `npx shadcn@latest add https://rareui.com/r/<item>.json` | Distinct interactive card stacks and media cards |
| [Luminare](https://github.com/mrkai77/Luminare) | macOS (SwiftUI) | BSD-3 | SwiftPM: `https://github.com/mrkai77/Luminare` | Native macOS grouped translucent sections and settings cards |
| [react-tilt](https://github.com/gfazioli/react-tilt) | React | MIT | `npm i @gfazioli/react-tilt` | 6 kB zero-dep damped-spring 3D tilt card with floating depth layers and glare |
| [cards-css](https://github.com/kongyo2/cards-css) | Any web | MIT | `npm i @kongyo2/cards-css` | Zero-dep holographic CSS card engine with 14 foil, prism and brushed-metal optics |
| [Atropos](https://github.com/nolimits4web/atropos) | React, Web | MIT | `npm i atropos` | 2 kB touch-friendly 3D parallax hover cards driven by pointer events and CSS 3D |
| [Driver.js](https://driverjs.com) | Any web | MIT | `npm i driver.js` | Lightweight framework-agnostic onboarding spotlight and product tour engine |
| [Onborda](https://onborda.dev) | React, Next | MIT | `npm i onborda` | Next.js App Router onboarding tours with custom cards and Motion spotlight transitions |
| [Sticker](https://github.com/bpisano/Sticker) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/bpisano/Sticker` | Metal holographic 3D tilt sticker shader with specular tuning for Apple platforms |
| [SwiftUIPhotoViewer](https://github.com/wnifirami/SwiftUIPhotoViewer) | iOS (SwiftUI/UIKit) | MIT | SwiftPM: `https://github.com/wnifirami/SwiftUIPhotoViewer` | Apple Photos-style full-screen lightbox with hero expand/collapse and zoom physics |
| [SwiftUI-LazyPager](https://github.com/gh123man/SwiftUI-LazyPager) | iOS (SwiftUI/UIKit) | MIT | SwiftPM: `https://github.com/gh123man/SwiftUI-LazyPager` | UIKit-backed lazy media pager with pinch-zoom and interactive swipe-to-dismiss |
| [CardDeckInteractions](https://github.com/framara/CardDeckInteractions) | iOS (SwiftUI/UIKit) | MIT | Copy-paste | Production gesture-conflict recipes for overlapping card stacks and ScrollView reorder |
| [Galeria](https://github.com/nandorojo/galeria) | React Native / Expo, Web | MIT | `npm i @nandorojo/galeria` | Native shared-element image lightbox with pinch-zoom and pan-to-dismiss over existing images |

---

## 8. Heroes & Landing Page Sections

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Tailark](https://tailark.com) | React, Next, Tailwind | MIT | `npx shadcn@latest add @tailark/<item>` | Modern marketing blocks (heroes, features, footers, social proof) in clean light/dark variants |
| [Launch UI](https://www.launchuicomponents.com) | React, Next, Tailwind | MIT | `npx shadcn@latest add <url>` | Fast, clean startup landing page sections (hero, FAQ, CTA, footer) built on shadcn/ui |
| [shadcn-studio](https://shadcnstudio.com) | React, Tailwind | MIT (open blocks) | `npx shadcn@latest add @shadcn-studio/<item>` | Large open-source library of shadcn sections, marketing blocks, and app shells |
| [Magic UI](https://magicui.design) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @magicui/<item>` | Animated marquees, hero visual accents, and interactive product demos |
| [Eldora UI](https://eldoraui.site) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @eldoraui/<item>` | Animated landing sections, testimonial marquees, and interactive hero blocks |
| [HyperUI](https://www.hyperui.dev) | Plain HTML + Tailwind | MIT | Copy-paste | Clean, dependency-free Tailwind marketing and e-commerce HTML sections |
| [Hyperiux Components](https://github.com/Hyperiux-Immersion-Labs/hyperiux-components) | Next.js, React | MIT free + Pro | `npx hyperiux add <effect>` | 75+ free immersive animation effects (image trails, particles, galaxies) installed as source |
| [Scrolltide](https://www.scrolltide.co) | Web, React | Check terms | Copy prompt or template | 200+ scroll-driven and 3D landing templates and components delivered as source plus prompts |
| [Beautiful UI](https://www.beautifului.dev) | React | Check terms | Copy-paste | Crafted primitives for AI-native interfaces (thinking traces, streaming text, approval cards) |

---

## 9. Pricing & Billing

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [BillingSDK](https://billingsdk.com) | React, Next, Tailwind | MIT | `npx shadcn@latest add @billingsdk/<item>` | Open-source SaaS billing UI: pricing layouts, usage meters, subscription management, invoices |
| [Tailark](https://tailark.com) | React, Next, Tailwind | MIT | `npx shadcn@latest add @tailark/<item>` | Restrained marketing pricing sections ready to adapt to single-tier or custom layouts |
| [Launch UI](https://www.launchuicomponents.com) | React, Next, Tailwind | MIT | `npx shadcn@latest add <url>` | Clean SaaS pricing and comparison sections built on shadcn/ui |

---

## 10. Charts & Data Visualization

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Recharts](https://recharts.org) | React | MIT | `npm i recharts` | Default general-purpose React charts (static and interactive dashboards) |
| [shadcn/ui Charts](https://ui.shadcn.com/charts) | React, Tailwind | MIT | `npx shadcn@latest add chart` | Copy-owned Recharts wrappers with tooltips, legends, and theme token support |
| [Liveline](https://github.com/benjitaylor/liveline) | React | MIT | `npm i liveline` | Real-time / streaming time-series charts where data points arrive live |
| [EvilCharts](https://evilcharts.com) | React, Tailwind | MIT | `npx shadcn@latest add @evilcharts/<item>` | Animated, opinionated chart blocks built on shadcn + Recharts |
| [Tremor](https://tremor.so) | React, Tailwind | Apache-2.0 | Copy-paste / `blocks.tremor.so` | Dashboard KPI cards, trackers, sparklines, and analytics blocks |
| [visx](https://airbnb.io/visx) | React | MIT | `npm i @visx/visx` | Low-level D3-powered React primitives for bespoke data visualizations |
| [Apache ECharts](https://echarts.apache.org) | Any web | Apache-2.0 | `npm i echarts` | High-density, canvas-accelerated charts (heatmaps, geo, large datasets) |
| [Chart.js](https://www.chartjs.org) | Any web | MIT | `npm i chart.js` | Lightweight framework-agnostic canvas charts |
| [D3](https://d3js.org) | Any web | ISC | `npm i d3` | Fully custom data visualizations when no chart library fits |
| [Swift Charts](https://developer.apple.com/documentation/charts) | iOS, macOS (SwiftUI) | Apple SDK | Built-in (`import Charts`) | Default native charts on all Apple platforms with VoiceOver audio graphs |
| [Vico](https://guide.vico.patrykandpatrick.com) | Android (Compose) | Apache-2.0 | Gradle (`com.patrykandpatrick.vico`) | Native Compose charts for Android |
| [Mebius Charts](https://www.mebius.design/freebies/charts) | React, Figma | Free | Copy code or MCP | 62 free animated shadcn chart components with matching Figma files |
| [BoardUI](https://www.boardui.com) | React, Tailwind | Free + Pro | CLI writes source | Dashboard and agentic-interface design system: 105 components, 19 charts, 400+ tokens |
| [Lightweight Charts](https://github.com/tradingview/lightweight-charts) | Any web | Apache-2.0 | `npm i lightweight-charts` | Compact, 60fps HTML5 Canvas financial and streaming time-series charts with plugin API |
| [uPlot](https://github.com/leeoniya/uPlot) | Any web | MIT | `npm i uplot` | ~50 kB Canvas 2D time-series plotter rendering 166k points in 25ms |
| [Observable Plot](https://github.com/observablehq/plot) | Any web | ISC | `npm i @observablehq/plot` | Concise grammar-of-graphics analytical plots with pointer tips and layered marks |
| [Unovis](https://github.com/f5/unovis) | React, Vue, Svelte, Angular | Apache-2.0 | `npm i @unovis/react @unovis/ts` | Modular strongly typed visualization framework with CSS-variable theming |
| [Chartory](https://usechartory.com) | React, Tailwind | MIT | `npx shadcn@latest add @chartory/<item>` | 100 zero-dependency MIT SVG chart types (Sankey, Gantt, heatmap, ridgeline, arc) for shadcn |
| [Bklit UI](https://bklit.com) | React, Tailwind | MIT | `npx shadcn@latest add @bklit/<item>` | Copy-paste streaming live-line tickers and morphing sparklines for shadcn |
| [gauge-ui](https://gauge-ui.dev) | React, Tailwind | MIT | `npx shadcn@latest add https://gauge-ui.dev/r/gauge.json` | Zero-dependency composable SVG gauge primitives with visual arc studio |
| [liveline-swift](https://github.com/ParthJadhav/liveline-swift) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/ParthJadhav/liveline-swift` | Dependency-free SwiftUI Canvas chart engine covering 49 real-time and telemetry chart kinds |
| [GaugeKit](https://github.com/antonmartinsson/GaugeKit) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/antonmartinsson/GaugeKit` | Minimal Apple Watch complication-style circular gauges and value rings |
| [react-native-graph](https://github.com/margelo/graph) | React Native / Expo | MIT | `npm i react-native-graph` | Margelo 120fps Skia line graph with fluid data morphing and pan-to-scrub |
| [Victory Native XL](https://github.com/FormidableLabs/victory-native-xl) | React Native / Expo | MIT | `npm i victory-native` | Production Skia + Reanimated charting toolkit with touch scrubbing |

---

## 11. Tables, Data Grids & Virtualized Lists

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [TanStack Table](https://tanstack.com/table) | React, Vue, Svelte, Solid | MIT | `npm i @tanstack/react-table` | Headless sorting, filtering, pagination, grouping, and pinning engine |
| [tablecn](https://table-cn.vercel.app) | React, Next, Tailwind | MIT | `npx shadcn@latest add @tablecn/<item>` | Full shadcn + TanStack Table + `nuqs` URL-synced filter builder and toolbar |
| [Dice UI Data Table](https://www.diceui.com) | React, Tailwind | MIT | `npx shadcn@latest add @diceui/data-table` | Accessible TanStack Table with faceted filters, sort lists, and command filters |
| [ReUI](https://reui.io) | React, Tailwind | MIT | `npx shadcn@latest add @reui/<item>` | Enterprise-ready TanStack data grids, pagination, and CRUD table layouts (Radix or Base UI) |
| [React Virtuoso](https://virtuoso.dev) | React | MIT | `npm i react-virtuoso` | Virtualization for infinite scroll, long lists, variable-height feeds, and large tables |
| [SwiftUI Table & List](https://developer.apple.com/documentation/swiftui/table) | macOS, iOS (SwiftUI) | Apple SDK | Built-in | Native sortable multi-column macOS tables and virtualized lists |
| [bazza/ui](https://ui.bazza.dev/docs/data-table-filter) | React, Tailwind | MIT | `npx shadcn@latest add https://ui.bazza.dev/r/filters` | Linear-inspired faceted `<DataTableFilter />` with TanStack Table and nuqs URL sync |

---

## 12. Animated Text & Numbers

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [NumberFlow](https://number-flow.barvian.me) | React, Vue, Svelte, Vanilla | MIT | `npm i @number-flow/react` | Smooth digit-by-digit animated counters, prices, and live metrics |
| [torph](https://torph.lochie.me) | React, Vue, Svelte | MIT | `npm i torph` | Clean, restrained animated text transitions for state changes and labels |
| [Motion Primitives](https://www.motion-primitives.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @motion-primitives/text-effect` | Unstyled, token-friendly text reveals, scrambles, loops, and rolling effects |
| [Fancy Components](https://fancycomponents.dev) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @fancy/<item>` | Expressive typographic effects, letter swaps, variable-font motion, and physics text |
| [React Bits](https://reactbits.dev) | React, Tailwind | MIT + CC | `npx shadcn@latest add @react-bits/<item>` | Large catalog of split text, blur text, kinetic type, and scramble effects |
| [Magic UI](https://magicui.design) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @magicui/<item>` | Word rotate, hyper text, sparkle/typing text, and marquees |
| [Eldora UI](https://eldoraui.site) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @eldoraui/<item>` | MIT-licensed headline reveals, blur-in, and wavy text effects |
| [GSAP SplitText](https://gsap.com/docs/v3/Plugins/SplitText/) | Any web | Standard GSAP (free) | `npm i gsap` | Line/word/character splitting with scroll choreography and resize reflow |
| [SwiftUI `.contentTransition(.numericText())`](https://developer.apple.com/documentation/swiftui/contenttransition/numerictext(countsdown:)) | iOS, macOS (SwiftUI) | Apple SDK | Built-in | Native animated counters and numeric transitions |
| [Trickle Kit](https://github.com/akaieuan/trickle-UI-kit) | React | MIT | shadcn registry | 47 pure-CSS text animation primitives, zero runtime and SSR-safe |
| [Shapeshift](https://shapeshiftui.vercel.app) | React | Check repo | Copy from repo | Text input that morphs into typed cards (plans, lists, colors, sums) as you type |
| [Streamdown](https://github.com/vercel/streamdown) | React | Apache-2.0 | `npm i streamdown` | Vercel streaming markdown renderer with smooth word/char reveals and AI streaming carets |
| [FlowToken](https://github.com/Ephibbs/flowtoken) | React | MIT | `npm i flowtoken` | LLM token stream renderer with blur-in, drop-in and fade entrance presets |
| [Griffo](https://www.griffo.dev) | React, Web | MIT | `npm i griffo` | Kerning-preserving character split and morph text animation library |
| [use-scramble](https://www.use-scramble.dev) | React | MIT | `npm i use-scramble` | Sub-1 kB zero-rerender DOM text scramble decoding hook |
| [react-split-flap-display](https://github.com/daformat/react-split-flap-display) | React | 0BSD | `npm i @daformat/react-split-flap-display` | Zero-dep headless Solari departure-board 3D flip text |
| [Magicaret](https://github.com/tinkink-net/magicaret) | React, Vue, Web | MIT | `npm i magicaret` | Smooth gliding animated input caret with gradient and trail styles |
| [TextMorph](https://github.com/dim971/textmorph-ios) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/dim971/textmorph-ios` | Native SwiftUI port of Torph: surviving characters slide to new slots instead of cross-fading |
| [NumberFlow Swift](https://github.com/danestves/numberflow) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/danestves/numberflow` | SwiftUI digit-wheel counter using critically-damped springs without view body re-evaluation |
| [RollingNumber](https://github.com/komodgn/rolling-number) | iOS (SwiftUI), Android (Compose) | Apache-2.0 | SwiftPM: `https://github.com/komodgn/rolling-number` | Interruptible rolling price/counter digits that animate only changed digits with VoiceOver |
| [FlowToken Swift](https://github.com/undivisible/flowtoken-swift) | iOS, macOS (SwiftUI) | ISC | SwiftPM: `https://github.com/undivisible/flowtoken-swift` | Zero-dep SwiftUI LLM streaming text animating only newly appended chunks |
| [FluidStreamKit](https://github.com/zhaziragaripolla/FluidStreamKit) | iOS, macOS (SwiftUI/TextKit 2) | MIT | SwiftPM: `https://github.com/zhaziragaripolla/FluidStreamKit` | 120 Hz ProMotion LLM streaming at 150 tok/s via CADisplayLink + TextKit 2 |
| [Prismic](https://github.com/twostraws/Prismic) | iOS, macOS (SwiftUI) | MIT | Copy-paste | iOS 18 `TextRenderer` glyph layout and Metal shader studies on real SwiftUI `Text` |
| [KaraokeText](https://github.com/WillSuo-Github/KaraokeText) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/WillSuo-Github/KaraokeText` | Apple Music-style per-glyph `TextRenderer` preserving kerning, CJK and emoji |
| [AnimateText](https://github.com/jasudev/AnimateText) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/jasudev/AnimateText` | Protocol-driven per-letter/word SwiftUI text animation primitive |
| [Marquee (SwiftUIKit)](https://github.com/SwiftUIKit/Marquee) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/SwiftUIKit/Marquee` | Overflow-aware SwiftUI marquee animating only when content exceeds container width |

---

## 13. Backgrounds, Shaders & 3D

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Paper Shaders](https://shaders.paper.design) | React, Vanilla JS | Apache-2.0 | `npm i @paper-design/shaders-react` | Zero-dependency WebGL mesh gradients, grain, dithering, and dot-orbit canvases |
| [shaderscn](https://www.shaderscn.com) | React, Tailwind | MIT | `npx shadcn@latest add @shaderscn/<item>` | Copy-paste shadcn hero/section wrappers powered by Paper Shaders |
| [React Bits](https://reactbits.dev) | React, Tailwind | MIT + CC | `npx shadcn@latest add @react-bits/<item>` | WebGL/Canvas animated backgrounds (aurora, silk, waves, grain, grids) |
| [Cobe](https://cobe.vercel.app) | React, Vanilla JS | MIT | `npm i cobe` | Lightweight (~5 kB) interactive 3D WebGL globe |
| [Magic UI](https://magicui.design) | React, Tailwind | MIT | `npx shadcn@latest add @magicui/<item>` | Subtle dot patterns, grid patterns, and animated beams |
| [Vortex](https://github.com/twostraws/Vortex) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/twostraws/Vortex` | High-performance SwiftUI particle effects (confetti, snow, rain, smoke) |
| [ConfettiSwiftUI](https://github.com/simibac/ConfettiSwiftUI) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/simibac/ConfettiSwiftUI` | Lightweight celebratory confetti cannon for SwiftUI |
| [Shaders](https://shaders.com) | React, Vue, Svelte, Solid, Vanilla JS | MIT | `npm i shaders` | 200+ WebGPU effect components designed with an agent and exported to framework code |
| [dithercn](https://dithercn.dev) | React, Tailwind | Open source | shadcn registry URL | Dither engine, dithered shaders, charts and UI for shadcn with an agent skill |
| [Canvas UI](https://canvasui.dev) | React, Vue, Svelte, Vanilla JS | Check repo | See install docs | Framework-agnostic canvas components: fluid sims, shader effects and 3D over live HTML (WebGL or WebGPU) |
| [Scroll Shaders](https://scrollshaders.com) | React, HTML | Check terms | Copy code or MP4 | Seamless-loop WebGL hero backgrounds: mesh, grain, dither, liquid metal and glass |
| [Glisse](https://glisse.kelvinzhang.com) | React | Open source | See docs | Liquid Glass components for the web with refraction, frost and dispersion in Chrome and Safari |
| [liquid-glass](https://glass.samasante.com) | Vanilla JS | MIT | `npm i @samasante/liquid-glass` | Zero-dependency real glass refraction over live DOM in Safari, Firefox and Chrome |
| [three.js](https://threejs.org) | Any web | MIT | `npm i three` | Default WebGL/WebGPU 3D scene engine for models, materials and cameras |
| [React Three Fiber](https://r3f.docs.pmnd.rs) | React | MIT | `npm i @react-three/fiber @react-three/drei` | Declarative three.js 3D scene graph in React |
| [react-postprocessing](https://github.com/pmndrs/react-postprocessing) | React | MIT | `npm i @react-three/postprocessing` | Bloom, depth of field, noise and other R3F post effects |
| [react-three-rapier](https://github.com/pmndrs/react-three-rapier) | React | MIT | `npm i @react-three/rapier` | Rapier physics for R3F scenes |
| [three.quarks](https://github.com/Alchemist0823/three.quarks) | Any web | MIT | `npm i three.quarks` | Particle system and VFX for three.js |
| [Babylon.js](https://www.babylonjs.com) | Any web | Apache-2.0 | `npm i @babylonjs/core` | Full 3D scene engine with physics, GUI and WebXR |
| [Lume](https://github.com/lume/lume) | Any web | Check repo | `npm i lume` | 3D HTML custom elements on three.js. The current release does not bundle |
| [Spline](https://spline.design) | React, Web | Runtime MIT, tool proprietary | `npm i @splinetool/react-spline` | Designer-made interactive 3D scenes embedded in a page |
| [OGL](https://github.com/oframe/ogl) | Any web | MIT | `npm i ogl` | Minimal (~8 kB) zero-dep WebGL library with Three.js-style camera/mesh ergonomics |
| [Unicorn Studio](https://unicorn.studio) | React, Vue, Svelte, Web | Freemium | `npm i unicornstudio` | WebGL2 runtime for authored fluted glass, ASCII dither, gradients and cursor trails |
| [Shader Lab](https://github.com/basementstudio/shader-lab) | React, Web | Apache-2.0 | `npm i @basementstudio/shader-lab` | Basement Studio WebGPU/TSL ASCII, dithering, CRT, halftone and pixel-sort postprocessing |
| [TypeGPU](https://github.com/software-mansion/TypeGPU) | Web, TypeScript | MIT | `npm i typegpu` | Type-safe TypeScript WebGPU/WGSL shaders with bloom, particles and GPU simulation modules |
| [Liquid Glass Registry](https://liquid-glass-interface.pages.dev) | React, Tailwind | MIT | `npx shadcn@latest add @liquid-glass/<item>` | Single WebGL2 shader drawing refracting liquid-glass buttons, tabs, sliders and switches |
| [@glass-hq/liquid-glass](https://github.com/glass-hq/liquid-glass) | React, Web | MIT | `npm i @glass-hq/liquid-glass` | 120 Hz WebGL2 worker liquid-glass refraction, frost and rim light for browsers and Electron |
| [liquidGL](https://github.com/naughtyduk/liquidGL) | Any web | MIT | `npm i liquid-gl` | WebGPU/WebGL refracted chromatic-aberrated glass lenses over fixed or sticky DOM |
| [ditherwave](https://github.com/sahilsaini5/ditherwave) | React, Web | MIT | `npm i ditherwave` | Sub-8 kB WebGL2 Bayer, halftone, ASCII and error-diffusion shader wrapper for media |
| [Dotgrain](https://dotgrain.space) | React, Tailwind | MIT | `npx shadcn@latest add @dotgrain/<item>` | Compact WebGL2 dither and ASCII backgrounds/controls preserving selectable DOM text |
| [Atelier](https://www.atelier-ui.com) | React, Next, R3F | MIT | `npx shadcn@latest add @atelier/<item>` | Shared-canvas WebGL2/R3F + Motion + Lenis shader distortion, trails and 3D galleries |
| [Morphiq](https://morphiq.prathampatel.design) | React, Tailwind | MIT | `npx shadcn@latest add @morphiq/<item>` | GPU prism lens, ferrofluid nav, variable pressure type and cursor ASCII fields |
| [Sekei Shad-FX](https://www.sekei.design/shad-fx) | React, Tailwind | MIT | `npx shadcn@latest add @sekei/<item>` | Source-owned canvas dither, fluid, beams, sonar rings and lightning effects |
| [mapcn](https://github.com/AnmolSaini16/mapcn) | React, Tailwind | MIT | `npx shadcn@latest add @mapcn/<item>` | Zero-config light/dark-adaptive MapLibre GL map components for shadcn/ui |
| [Inferno](https://github.com/twostraws/Inferno) | iOS, macOS (SwiftUI/Metal) | MIT | Copy-paste | Canonical open-source SwiftUI Metal shader collection (`Sources/Inferno`), transitions and `VariableBlur` |
| [SwiftUIShaders](https://github.com/krispuckett/SwiftUIShaders) | iOS (SwiftUI/Metal) | MIT | Copy-paste | 41 production-tested Metal shaders extracted from Epilogue, pruned to look crisp over photos |
| [ShaderKit](https://github.com/jamesrochabrun/ShaderKit) | iOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/jamesrochabrun/ShaderKit` | Composable Metal shader `.foil()`, `.lightSweep()`, holographic card containers and jelly controls |
| [PaperShadersSwiftUI](https://github.com/AndreFrelicot/paper-shaders-swift) | iOS, macOS (SwiftUI/Metal) | Apache-2.0 | SwiftPM: `https://github.com/AndreFrelicot/paper-shaders-swift` | Zero-dep Swift/Metal port of all 29 Paper Shaders validated against WebGL golden renders |
| [Glur](https://github.com/joogps/Glur) | iOS, macOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/joogps/Glur` | Pure-Metal progressive blur for SwiftUI isolating the public `.glur()` shader product |
| [Variablur](https://github.com/daprice/Variablur) | iOS, macOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/daprice/Variablur` | Per-pixel variable Gaussian blur driven by any `GraphicsContext` mask (100% public API) |
| [nikstar/VariableBlur](https://github.com/nikstar/VariableBlur) | iOS (SwiftUI/UIKit) | MIT | Copy-paste | Single-file live backdrop variable blur refinement with dark/light mode fixes |
| [FluidGradient](https://github.com/Cindori/FluidGradient) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/Cindori/FluidGradient` | CoreAnimation organic fluid gradient avoiding per-frame SwiftUI view-tree invalidations |
| [ColorfulX](https://github.com/Lakr233/ColorfulX) | iOS, macOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/Lakr233/ColorfulX` | Metal compute 8-stop gradient renderer with perceptual LAB interpolation and springs |
| [MeshingKit](https://github.com/rryam/MeshingKit) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/rryam/MeshingKit` | 68 ready-to-render animated SwiftUI `MeshGradient` templates |
| [LiquidGlassReference](https://github.com/conorluddy/LiquidGlassReference) | iOS, macOS (SwiftUI) | MIT | Copy-paste | Xcode-verified technical reference for iOS 26 `GlassEffectContainer` and `.glassEffectID` |
| [UniversalGlass](https://github.com/Aeastr/UniversalGlass) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/Aeastr/UniversalGlass` | Anchor-grouped Liquid Glass union containers on iOS 17/18 routing to native glass on iOS 26 |
| [anuero/LiquidGlass](https://github.com/anuero/LiquidGlass) | iOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/anuero/LiquidGlass` | Single-shader Metal Snell refraction and RGB dispersion using public APIs |
| [iOS-Backports](https://github.com/superwall/iOS-Backports) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/superwall/iOS-Backports` | Clean `.backport.glassEffect()` modifier eliminating `#available(iOS 26, *)` boilerplate |
| [dissolve](https://github.com/dissolve-ui/dissolve) | React Native / Expo | MIT | `npm i dissolve-ui` | Skia Atlas 6,000-grain dissolve, melt and peel view transitions on the UI thread |
| [react-native-skia-shaders](https://github.com/jshaker/react-native-skia-shaders) | React Native / Expo | Apache-2.0 | `npm i react-native-skia-shaders` | Paper Shaders ported to SkSL for React Native Skia and Web CanvasKit |
| [@callstack/liquid-glass](https://github.com/callstack/liquid-glass) | React Native / Expo | MIT | `npm i @callstack/liquid-glass` | Native iOS 26 Liquid Glass view for RN with automatic contrast adaptation |
| [Haze](https://github.com/chrisbanes/haze) | Android (Compose) | Apache-2.0 | Gradle (`dev.chrisbanes.haze:haze`) | Modular Compose Multiplatform source capture, blur and refraction-driven glass |
| [Liquid (Compose)](https://github.com/FletchMcKee/liquid) | Android (Compose) | Apache-2.0 | Gradle (`io.github.fletchmckee.liquid:liquid`) | RuntimeShader dynamic frosted glass lenses and chromatic dispersion for Compose |

---

## 14. Motion Engines & Media Animation

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Motion](https://motion.dev) | React, Vanilla JS | MIT | `npm i motion` | Web animation engine with springs, shared element transitions, layout animations, exit animations and gestures |
| [GSAP](https://gsap.com) | Any web | Standard GSAP (free incl. plugins) | `npm i gsap` | Scroll animation with ScrollTrigger, timelines, SplitText, MorphSVG, and Flip |
| [AutoAnimate](https://auto-animate.formkit.com) | React, Vue, Svelte, Vanilla | MIT | `npm i @formkit/auto-animate` | Animated list insertion, removal and reorder transitions |
| [React Spring](https://www.react-spring.dev) | React | MIT | `npm i @react-spring/web` | Physics-driven spring interpolations (use if already in project) |
| [Rive](https://rive.app) | Web, iOS, Android, RN | MIT (runtimes) | `npm i @rive-app/react-canvas` / `rive-ios` | Interactive vector animations driven by state machines |
| [Lottie](https://airbnb.io/lottie) | Web, iOS, Android, RN | MIT / Apache-2.0 | `npm i @lottiefiles/dotlottie-react` / `lottie-ios` | Playback of exported After Effects / vector animations |
| [Reanimated](https://docs.swmansion.com/react-native-reanimated/) | React Native / Expo | MIT | `npx expo install react-native-reanimated` | Animated list layout transitions, gesture and spring animations in React Native |
| [SwiftUI Animation](https://developer.apple.com/documentation/swiftui/animation) | iOS, macOS | Apple SDK | Built-in | Shared element transitions, native springs, `PhaseAnimator`, `KeyframeAnimator`, `matchedGeometryEffect` |
| [Theatre.js](https://www.theatrejs.com) | Any web, React | Apache-2.0 core, AGPL studio | `npm i @theatre/core` | Keyframe timeline editor in the browser for three.js and DOM motion (studio is dev-only) |
| [Motion Canvas](https://motioncanvas.io) | TypeScript | MIT | `npm init @motion-canvas@latest` | Code-driven explainer animations and video rendered from generator timelines |
| [Remotion](https://www.remotion.dev) | React | Remotion license (company license for larger orgs) | `npx create-video@latest` | Programmatic React video with official agent skills |
| [snapcn](https://snapcn.dev) | React (Remotion) | MIT + Pro | `npx shadcn@latest add @snapcn/<item>` | Remotion components for product demo videos: text reveals, device frames, terminals, AI chat streams |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | Web, HTML | Apache-2.0 | See repo | HTML-based video composition framework for agent-made motion graphics |
| [Manim](https://www.manim.community) | Python | MIT | `pip install manim` | Animated math diagrams and explainers |
| [Konva](https://konvajs.org) | Any web | MIT | `npm i konva` | 2D canvas scene graph with drag, transforms and animation; react-konva and vue-konva adapters |
| [Two.js](https://two.js.org) | Any web | MIT | `npm i two.js` | Renderer-agnostic 2D drawing (SVG, canvas, WebGL) |
| [Shifty](https://github.com/jeremyckahn/shifty) | Any web | MIT | `npm i shifty` | Tiny tweening engine for custom animation loops |
| [TweenJS](https://github.com/CreateJS/TweenJS) | Any web | MIT | `npm i @createjs/tweenjs` | Classic chained tweening for CreateJS and plain objects |
| [Ola](https://github.com/franciscop/ola) | Any web | MIT | `npm i ola` | Smooth interpolated values over time for counters and gauges |
| [Proton](https://github.com/drawcall/Proton) | Any web | MIT | `npm i proton-engine` | Lightweight 2D/3D particle engine |
| [gifenc](https://github.com/mattdesl/gifenc) | Any web | MIT | `npm i gifenc` | Fast in-browser GIF encoding for exporting animations |
| [Tweakpane](https://tweakpane.github.io/docs/) | Any web | MIT | `npm i tweakpane` | Compact parameter panel for tuning animation and shader values |
| [Transitions.dev](https://transitions.dev) | Web, React | Free + Pro | `npx transitions-dev list` | 66 crafted UI transitions plus a builder and agent skill |
| [Subframe Motion](https://www.subframe.com/motion) | React | Open source | MCP or copy-paste | 300+ open-source React animations, Motion components and WebGL shaders searchable over MCP |
| [Motion AI Kit](https://github.com/motiondivision/ai-kit) | React, Web | No license declared | Cursor plugin | Motion docs search, CSS spring generation and animation audits for agents |
| [LottieFiles](https://lottiefiles.com) | Web, iOS, Android, RN | Per-asset terms | `npm i @lottiefiles/dotlottie-react` | Marketplace and tooling for ready-made Lottie animations |
| [Wave](https://github.com/jtrivedi/Wave) | iOS, macOS (SwiftUI/UIKit/AppKit) | MIT | SwiftPM: `https://github.com/jtrivedi/Wave` | Zero-dep spring physics engine by Janum Trivedi where every animation is retargetable in-flight preserving velocity |
| [Motion (b3ll)](https://github.com/b3ll/Motion) | iOS, macOS (SwiftUI/UIKit/AppKit) | BSD-2 | SwiftPM: `https://github.com/b3ll/Motion` | Adam Bell's 120fps SIMD interruptible spring and decay engine for gestural interfaces |
| [Kinetics](https://github.com/roberthein/Kinetics) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/roberthein/Kinetics` | Swift 6 calibrated spring and rubber-band primitives for SwiftUI |
| [SwiftUI-Motion-Library](https://github.com/BigTsung/SwiftUI-Motion-Library) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/BigTsung/SwiftUI-Motion-Library` | Zero-dep Swift 6 component × trigger motion presets and Metal shaders with `llms.txt` |
| [Portal](https://github.com/Aeastr/Portal) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/Aeastr/Portal` | Lifts live SwiftUI views above layout hierarchy for shared-element transitions without resetting state |
| [swiftui-navigation-transitions](https://github.com/davdroman/swiftui-navigation-transitions) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/davdroman/swiftui-navigation-transitions` | Declarative spring push/pop transition DSL for SwiftUI `NavigationStack` |
| [swiftui-snap-dragging-modifier](https://github.com/FluidGroup/swiftui-snap-dragging-modifier) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/FluidGroup/swiftui-snap-dragging-modifier` | Velocity-tracking rubber-band drag gestures with directional scroll-view ownership |
| [FluidInterfaceKit](https://github.com/FluidGroup/FluidInterfaceKit) | iOS (UIKit) | MIT | SwiftPM: `https://github.com/FluidGroup/FluidInterfaceKit` | Production UIKit fluid stacks, gestures, PiP and snackbars for gestural apps |
| [MorphingView](https://github.com/harlanhaskins/MorphingView) | iOS (SwiftUI/UIKit) | MIT | SwiftPM: `https://github.com/harlanhaskins/MorphingView` | Smooth view-to-view SwiftUI morphing container matching iOS context menus and zoom morphs |
| [NotchTransition](https://github.com/kovs705/NotchTransition) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/kovs705/NotchTransition` | Expands a rounded shell directly out of the Dynamic Island/notch into a full-screen view |
| [motion-lab](https://github.com/tommypurcell/motion-lab) | iOS, macOS (SwiftUI) | MIT | Copy-paste | 24 dependency-free SwiftUI micro-interaction studies (morphing menus, gooey glass, AI orbs) |
| [fluid-interfaces](https://github.com/nathangitter/fluid-interfaces) | iOS (UIKit) | Apache-2.0 | Copy-paste | Canonical WWDC18 Designing Fluid Interfaces recipes (rubberbanding, spring projection, momentum) |
| [FluidInterfacesSwiftUI](https://github.com/FradSer/FluidInterfacesSwiftUI) | iOS, macOS (SwiftUI) | MIT | Copy-paste | WWDC18 Designing Fluid Interfaces rebuilt with Swift 6, `glassEffect` and `.sensoryFeedback` |
| [Lenis](https://github.com/darkroomengineering/lenis) | Any web | MIT | `npm i lenis` | ~3.5 kB smooth scroll preserving native sticky, anchors, find-in-page and mobile touch |
| [Tempus](https://github.com/darkroomengineering/tempus) | Any web | MIT | `npm i @darkroom.engineering/tempus` | Unified `requestAnimationFrame` manager syncing GSAP, Lenis and WebGL cleanly |
| [next-view-transitions](https://github.com/shuding/next-view-transitions) | React, Next | MIT | `npm i next-view-transitions` | Zero-bloat `document.startViewTransition()` wrapper for Next.js App Router |
| [Swup](https://github.com/swup/swup) | Any web, Astro | MIT | `npm i swup` | Extensible MPA/Astro page transitions with native View Transitions and fallback hooks |
| [Taxi.js](https://github.com/craftedbygc/taxi) | Any web | BSD-3 | `npm i @unseenco/taxi` | Persists WebGL canvases, audio and Lenis across page transitions |
| [Open Props](https://open-props.style) | Any web | MIT | `npm i open-props` | Zero-runtime CSS custom properties including 36+ curated easing, spring and bounce tokens |
| [spring-easing](https://github.com/okikio/spring-easing) | Any web | MIT | `npm i spring-easing` | Physics spring solver emitting native CSS `linear()` curves and WAAPI keyframes |
| [tw-animate-css](https://github.com/Wombosvideo/tw-animate-css) | Any web, Tailwind | MIT | `npm i -D tw-animate-css` | CSS-first animation utility layer for Tailwind v4 `data-state` enter/exit transitions |
| [wobble](https://github.com/skevy/wobble) | Any JS/TS | MIT | `npm i wobble` | 1.7 kB damped harmonic oscillator modeled on Apple `CASpringAnimation` |
| [Svelte Motion](https://www.npmjs.com/package/@humanspeak/svelte-motion) | Svelte | MIT | `npm i @humanspeak/svelte-motion` | Framer Motion-compatible springs, exit transitions and FLIP layout motion for Svelte 5 |
| [Inspira UI](https://github.com/unovue/inspira-ui) | Vue / Nuxt | MIT | Copy-paste | Copy-paste animated shadcn-vue + motion-v components, text effects and WebGL shaders |
| [Svelte Bits](https://github.com/DavidHDev/svelte-bits) | Svelte | MIT | Copy-paste | 217 single-file animated Svelte 5 components and shader backgrounds with MCP |
| [Vue Bits](https://github.com/DavidHDev/vue-bits) | Vue / Nuxt | MIT | Copy-paste | 217 single-file animated Vue 3/Nuxt components, text effects and shaders |
| [Moti](https://github.com/nandorojo/moti) | React Native / Expo, Web | MIT | `npm i moti` | Framer Motion-style declarative mount/unmount and variant animations on Reanimated |
| [Kinetik UI](https://github.com/NURULLAHTURGUT/kinetikui) | React Native / Expo | MIT | `npx kinetik-ui add <item>` | 158 Reanimated 4 + Gesture Handler + Skia animated Expo components with MCP |
| [SwipeUI](https://swipeui.app) | React Native / Expo | MIT | Copy-paste | 106 motion-first Reanimated 4 Expo components (morphing selects, gliding toggles) |
| [react-native-screen-transitions](https://github.com/eds2002/react-native-screen-transitions) | React Native / Expo | MIT | `npm i react-native-screen-transitions` | Gesture-driven iOS-caliber zoom and scroll-aware sheet route transitions |
| [react-native-shared-hero](https://github.com/maitrungduc1410/react-native-shared-hero) | React Native / Expo | MIT | `npm i react-native-shared-hero` | Fabric window-level shared hero transitions using native `CASpringAnimation` physics |
| [react-native-header-motion](https://github.com/pawicao/react-native-header-motion) | React Native / Expo | MIT | `npm i react-native-header-motion` | Unstyled scroll-driven collapsible header plumbing on Reanimated 4 + Worklets |
| [@animatereactnative/stagger](https://github.com/animate-react-native/stagger) | React Native / Expo, Web | MIT | `npm i @animatereactnative/stagger` | Lightweight 120fps Reanimated group stagger orchestrator |
| [Orbital](https://github.com/skydoves/Orbital) | Android (Compose) | Apache-2.0 | Gradle (`com.github.skydoves:orbital`) | Declarative shared-element transitions with decoupled position and bounds springs |

---

## 15. Rich Text, Markdown & Code Editors

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Tiptap](https://tiptap.dev) | React, Vue, Vanilla | MIT (core) | `npm i @tiptap/react @tiptap/starter-kit` | Headless ProseMirror rich-text editor; pair with shadcn/Base UI toolbars |
| [Plate](https://platejs.org) | React, Tailwind | MIT (core) | `npx shadcn@latest add @plate/<item>` | Full shadcn-native rich text & Notion-style editor with AI and slash commands |
| [ProseKit](https://prosekit.dev) | React, Vue, Svelte, Solid | MIT | `npx shadcn@latest add @prosekit/<item>` | Lightweight cross-framework ProseMirror editor with shadcn registry blocks |
| [Shiki](https://shiki.style) | Any web | MIT | `npm i shiki` | VS Code-grade syntax highlighting using TextMate grammars and themes |
| [CodeEditSourceEditor](https://github.com/CodeEditApp/CodeEditSourceEditor) | macOS (SwiftUI/AppKit) | MIT | SwiftPM: `https://github.com/CodeEditApp/CodeEditSourceEditor` | Native Tree-sitter code editor for macOS apps (line numbers, minimap, completion) |
| [Textual](https://github.com/gonzalezreal/textual) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/gonzalezreal/textual` | Rich Markdown rendering in SwiftUI (replaces maintenance-mode MarkdownUI) |
| [pdfcn](https://www.pdfcn.dev) | React | MIT | Add `"@pdfcn": "https://www.pdfcn.dev/r/{name}.json"` to registries, then `npx shadcn@latest add @pdfcn/takumi/text` | shadcn-style PDF components and blocks (invoices, reports) built on Takumi and Forme |
| [React Email](https://react.email) | React | MIT | `npm i @react-email/components` | Email templates written as React components |
| [BlockNote](https://github.com/TypeCellOS/BlockNote) | React | MPL-2.0 | `npm i @blocknote/core @blocknote/react @blocknote/shadcn` | Notion-style Tiptap block editor with real-time collab and native shadcn styling |
| [Novel](https://github.com/steven-tey/novel) | React, Next | Apache-2.0 | Copy-paste | Tiptap WYSIWYG editor with slash commands and AI autocompletion |
| [STTextView](https://github.com/krzyzanowskim/STTextView) | iOS, macOS (SwiftUI/AppKit/UIKit) | MIT | SwiftPM: `https://github.com/krzyzanowskim/STTextView` | High-craft TextKit 2 text and code editor with SwiftUI wrapper and plugin architecture |
| [RichTextKit](https://github.com/danielsaidi/RichTextKit) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/danielsaidi/RichTextKit` | Mature SwiftUI rich text editor bridging NSTextView and UITextView |
| [HighlightSwift](https://github.com/appstefan/HighlightSwift) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/appstefan/HighlightSwift` | Dark Mode-aware SwiftUI syntax-highlighted code view |

---

## 16. AI, Chat & Workflow UI

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [AI SDK Elements](https://elements.ai-sdk.dev) | React, Tailwind | Apache-2.0 | `npx shadcn@latest add @ai-elements/<item>` | Composable shadcn AI blocks: messages, prompt input, reasoning, tool calls, code artifacts, voice |
| [assistant-ui](https://www.assistant-ui.com) | React, Tailwind | MIT | `npx shadcn@latest add @assistant-ui/<item>` | Radix-style primitives for AI chat with streaming, branching, and multi-backend adapters |
| [React Flow (xyflow)](https://reactflow.dev) | React | MIT | `npm i @xyflow/react` | Node-based editors, agent workflows, canvases, and interactive diagrams |
| [CopilotKit](https://copilotkit.ai) | React | MIT | `npm i @copilotkit/react-core @copilotkit/react-ui maplibre-gl` | In-app AI copilots, generative UI, and agent-state syncing |
| [HextaUI](https://hextaui.com) | React, Tailwind | MIT | `npx shadcn@latest add @hextaui/<item>` | Base UI AI chat and prompt blocks with hard-state handling |
| [affectUI](https://github.com/flohoeller/affectui) | React, Tailwind | MIT + Pro | shadcn or MCP | Agent UI: run trees, tool calls, traces, handoffs and approvals, plus app components |
| [json-render](https://github.com/vercel-labs/json-render) | React | Apache-2.0 | See repo | Generative UI: render model-produced JSON into a guarded component catalog |
| [Agentation](https://www.npmjs.com/package/agentation) | React | PolyForm Shield (no competing use) | `npm i agentation` | Click elements and annotate them so coding agents get selectors and positions for fixes |
| [ElevenLabs UI](https://github.com/elevenlabs/ui) | React, Tailwind | MIT | Copy-paste | Voice and multimodal shadcn registry (`npx @elevenlabs/cli@latest components add <item>`): live/mic/recording waveforms and audio scrubbers |
| [LiveKit Agents UI](https://docs.livekit.io/frontends/agents-ui) | React, Tailwind | Apache-2.0 | `npx shadcn@latest add @agents-ui/<item>` | Five audio-reactive voice visualizers (Wave, Aura, Radial, Grid, Bar) and WebRTC transcripts |
| [Pipecat UI](https://github.com/pipecat-ai/pipecat-ui) | React, Tailwind | BSD-2 | `npx shadcn@latest add @pipecat/<item>` | Base UI voice registry with mel-band audio core and duplex interruption timeline |
| [prompt-kit](https://github.com/ibelick/prompt-kit) | React, Tailwind | MIT | Copy-paste | Crisp prompt composers, action toolbars and streaming agent blocks for shadcn/ui |
| [Orbish](https://orbish.rushikeshmahajan.com) | React, Tailwind | MIT | `npx shadcn@latest add @orbish/<item>` | 64 distinct 3D dot-canvas AI agent thinking-state orbs (searching, solving, listening) |
| [Motiq](https://motiq.dev) | React, Tailwind | MIT | `npx shadcn@latest add @motiq/<item>` | 86 AI and developer workflow micro-interactions (response stream, tool-call timelines) |
| [AIOrb](https://github.com/Jazzik/AIOrb) | iOS, macOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/Jazzik/AIOrb` | Zero-dep SwiftUI + Metal audio-reactive AI orb with three hot-swappable GPU engines |
| [SiriGlass](https://github.com/haplollc/SiriGlass) | iOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/haplollc/SiriGlass` | Single-modifier overlay pouring voice-reactive Liquid Glass from the Dynamic Island |
| [murmur](https://github.com/krispuckett/murmur) | iOS, macOS (SwiftUI/Metal) | MIT | SwiftPM: `https://github.com/krispuckett/murmur` | Volumetric Metal glass AI orbs and chat pills reacting to voice level and token stream |
| [Luce UI](https://luceui.dev) | React Native / Expo | MIT | Copy-paste | 9 Reanimated 4 + Skia AI micro-interactions (thinking shimmer, stream text, voice wave) |

---

## 17. Drag & Drop, Calendars, Audio & Utilities

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [dnd kit](https://dndkit.com) | React | MIT | `npm i @dnd-kit/core @dnd-kit/sortable` | Accessible drag-and-drop to reorder sortable lists, kanban boards, and grids |
| [Dice UI Kanban](https://www.diceui.com) | React, Tailwind | MIT | `npx shadcn@latest add @diceui/kanban` | Pre-wired accessible kanban board and media player for shadcn/ui |
| [Schedule-X](https://schedule-x.dev) | React, Vue, Svelte, Vanilla | MIT (core) | `npm i @schedule-x/react @schedule-x/calendar` | Full day/week/month event calendars and scheduling grids |
| [Audio UI](https://www.audio-ui.dev) | React, Tailwind | MIT | `npx shadcn@latest add @audio-ui/<item>` | Accessible audio controls: knobs, faders, XY pads, meters, waveforms |
| [Satori](https://github.com/vercel/satori) | Node / Edge (React) | MPL-2.0 | `npm i satori` | Dynamic OG images rendered from HTML/CSS JSX to SVG |
| [SwiftUI-Introspect](https://github.com/siteline/swiftui-introspect) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/siteline/swiftui-introspect` | Safely reach underlying UIKit/AppKit views when SwiftUI lacks a modifier |
| [Defaults](https://github.com/sindresorhus/Defaults) | iOS, macOS (Swift) | MIT | SwiftPM: `https://github.com/sindresorhus/Defaults` | Strongly-typed `UserDefaults` with SwiftUI `@Default` property wrapper |
| [LaunchAtLogin-Modern](https://github.com/sindresorhus/LaunchAtLogin-Modern) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/sindresorhus/LaunchAtLogin-Modern` | Drop-in `LaunchAtLogin.Toggle()` backed by `SMAppService` |
| [Sparkle](https://sparkle-project.org) | macOS | MIT | SwiftPM: `https://github.com/sparkle-project/Sparkle` | Standard auto-update framework for notarized Developer ID Mac apps |
| [Nuke](https://github.com/kean/Nuke) / [Kingfisher](https://github.com/onevcat/Kingfisher) | iOS, macOS (SwiftUI) | MIT | SwiftPM | Fast remote image loading, decoding, and caching in SwiftUI |
| [SwiftUI-Shimmer](https://github.com/markiv/SwiftUI-Shimmer) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/markiv/SwiftUI-Shimmer` | Clean skeleton loading `.redacted` shimmer modifier |
| [ActivityIndicatorView](https://github.com/exyte/ActivityIndicatorView) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/exyte/ActivityIndicatorView` | Pre-built SwiftUI loading spinners when `ProgressView` isn't enough |
| [Use Gesture](https://github.com/pmndrs/use-gesture) | React, Web | MIT | `npm i @use-gesture/react` | Mouse, touch and trackpad gesture hooks exposing velocity, delta, offset and bounds |
| [Swapy](https://github.com/TahaSh/swapy) | Any web | GPL-3.0 / Commercial | `npm i swapy` | Drop-in animated drag-to-swap grid over any existing layout |
| [Video.js 10](https://www.npmjs.com/package/@videojs/react) | React, Web | Apache-2.0 | `npm i @videojs/react` | Composable React/HTML media player unifying Vidstack, Plyr and Media Chrome |
| [Media Chrome](https://www.npmjs.com/package/media-chrome) | Any web | MIT | `npm i media-chrome` | Composable CSS-styled media player custom elements by Mux |
| [audiocn/ui](https://github.com/audiocn/ui) | React, Tailwind | MIT | Copy-paste | 24 shadcn/Base UI SVG knobs, dB faders, peak meters, mixers and seekable waveforms |
| [waves-cn](https://github.com/Ziane-Badreddine/waves-cn) | React, Tailwind | MIT | `npx shadcn@latest add @waves-cn/<item>` | 11 shadcn waveform components wrapping wavesurfer.js regions, spectrogram and recorder |
| [WaveformKit](https://github.com/GRimAce11/WaveformKit) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/GRimAce11/WaveformKit` | Interactive SwiftUI audio waveform scrubber, zoom, range selection and live FFT |
| [apple-like-waves](https://github.com/kmgcc/apple-like-waves) | iOS, macOS (SwiftUI/AppKit) | MIT | SwiftPM: `https://github.com/kmgcc/apple-like-waves` | Apple-inspired spring-animated PCM capsule spectrum visualizer |
| [AudioKit Controls](https://github.com/AudioKit/Controls) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/AudioKit/Controls` | Composable SwiftUI audio knobs, indexed sliders, pitch wheels, ribbons and XY pads |
| [AudioKit Flow](https://github.com/AudioKit/Flow) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/AudioKit/Flow` | Battle-tested generic SwiftUI node-graph editor for modular routing canvases |
| [CanvasKit](https://github.com/dvclmn/CanvasKit) | macOS (SwiftUI) | BSD-3 | SwiftPM: `https://github.com/dvclmn/CanvasKit` | SwiftUI viewport adding trackpad pan, pinch zoom and pointer coordinate mapping |
| [reorderable](https://github.com/visfitness/reorderable) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/visfitness/reorderable` | Crisp `DragGesture`-based `ReorderableVStack`/`HStack` replacing sluggish `.onDrag` |
| [ScrollKit](https://github.com/danielsaidi/ScrollKit) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/danielsaidi/ScrollKit` | Continuous scroll offset tracking and stretchy collapsing sticky hero headers |

---

## 18. Icons, Brand Logos & Self-Hosted Fonts

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Phosphor Icons](https://phosphoricons.com) | React, Vue, Svelte, Swift | MIT | `npm i @phosphor-icons/react` | Versatile web icon set: 6 weights (thin to duotone), crisp and consistent |
| [SF Symbols](https://developer.apple.com/sf-symbols/) | iOS, macOS, visionOS | Apple SDK | Built-in (`Image(systemName:)`) | Default Apple icon set with `.symbolEffect` animations and weight matching |
| [SFSafeSymbols](https://github.com/SFSafeSymbols/SFSafeSymbols) | iOS, macOS (Swift) | MIT | SwiftPM: `https://github.com/SFSafeSymbols/SFSafeSymbols` | Compile-time-safe SF Symbol enums so symbol names never silently break |
| [Lucide](https://lucide.dev) | Web, RN | ISC | `npm i lucide-react` | Default shadcn/ui icon set; clean 2px outline icons |
| [lucide-animated](https://lucide-animated.com) | React, Motion | MIT | `npx shadcn@latest add @lucide-animated/<item>` | Smooth micro-animated Lucide icons |
| [svgl](https://svgl.app) | React, Web | MIT / Brand | `npx shadcn@latest add @svgl/<item>` | Clean SVG brand and tech logos (never hand-draw brand SVGs) |
| [Heroicons](https://heroicons.com) | React, Vue | MIT | `npm i @heroicons/react` | Clean Tailwind-matched icon set |
| [heroicons-animated](https://www.heroicons-animated.com) | React, Motion | MIT | `npx shadcn@latest add @heroicons-animated/<item>` | Subtle micro-animated Heroicons |
| [Tabler Icons](https://tabler.io/icons) | Web | MIT | `npm i @tabler/icons-react` | Large 2px-stroke open-source icon catalog |
| [Iconify](https://iconify.design) | Any web | MIT | `npm i @iconify/react` | Unified loader for 200k+ open-source icons across sets |
| [Material Symbols](https://fonts.google.com/icons) | Android, Web | Apache-2.0 | Built-in (Compose) / Fontsource | Default icons for Android / Material 3 |
| [Fontshare](https://www.fontshare.com) | Web | Free commercial | Self-host WOFF2 | Distinctive display and body fonts (Satoshi, General Sans, Cabinet, Boska, etc.) |
| [Fontsource](https://fontsource.org) | Web | Open (OFL) | `npm i @fontsource/<font>` | Self-host any open font cleanly (including `@fontsource/inter`) with zero CDN requests |
| [Geist](https://vercel.com/font) | Web | OFL | `npm i geist` | Vercel's geometric sans and mono typeface family |
| [Apple System Fonts](https://developer.apple.com/fonts/) | iOS, macOS | Apple SDK | Built-in (`.font(.body)`) | SF Pro, SF Compact, SF Mono, New York with Dynamic Type |
| [Jiggicons](https://jiggicons.com) | Web, React | 80 free, paid full set | See docs | 6,000+ animated SVG icons in five styles with spatial audio |
| [3dicons](https://3dicons.co) | Web, Figma | Open source + premium | Download | 1,500+ 3D icon renders |
| [Iconly Pro](https://iconly.pro) | Web, Figma | Paid | Download | 40,000+ flat, 3D and animated icons |
| [Vitrum](https://usevitrum.com) | Web | Check terms | Web app export | Turn an SVG or logo into a 3D glass or metal icon (PNG, GLB, STL) |
| [Grainient](https://grainient.supply) | Web, Figma | Free + paid | Download | Grainy, smooth and animated gradient background and shader background packs |
| [Backgrounds Supply](https://backgrounds.supply) | Web | Free + paid | Download | Halftone, grain and animated gradient background packs and generators |
| [Feral UI Gradients](https://feralui.dev/gradients) | Web | Free | Export CSS or image | Mesh, grainy and animated gradient background generator |
| [AnimateIcons](https://github.com/Avijit07x/animateicons) | React, Vue, Angular, Web | MIT | `npm i @animateicons/react` | 1,500 frame-verified animated Lucide/Huge icons across frameworks |
| [Its Hover](https://github.com/itshover/itshover) | React, Motion | Apache-2.0 | Copy-paste | Physics-tuned Motion animated SVG icons for shadcn with physical intent |
| [morphicons](https://github.com/guillermolg00/morphicons) | React, Vue, Svelte, Web | MIT | `npm i morphicons` | Zero-dep universal spring SVG morphing between any two Lucide/Heroicons/Phosphor icons |
| [Flubber](https://github.com/veltman/flubber) | Any web | MIT | `npm i flubber` | Smooth geometric interpolation between topologically mismatched SVG paths |
| [line-md](https://github.com/cyberalien/line-md) | Any web | MIT | Copy-paste | Stroke draw-in animated SVG icons in native SVG, CSS and frame-rendered formats |

---

## 19. UI Sound Design & Haptics

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [UI SFX (uisfx)](https://github.com/romainsimon/uisfx) | Any web | MIT / CC0 | `npm i uisfx` | 78 semantic UI cues across 12 sonic personalities with spam throttling and AudioContext guards |
| [soundcn](https://github.com/kapishdima/soundcn) | React, Tailwind | MIT | `npx shadcn@latest add @soundcn/<item>` | 700+ inline Web Audio UI sound effects installed as owned zero-dep TS modules |
| [foley](https://github.com/eakbulut/foley) | Any web | MIT | `npm i @foleyjs/core` | 8.8 kB zero-dep procedural UI sound synthesizer across 4 themes with spatial panning |
| [foleykit](https://github.com/rudqlsdla/foleykit) | React, Web | MIT / CC0 | `npx shadcn@latest add https://rudqlsdla.github.io/foleykit/r/ui-glass-click.json` | 1,000 procedural UI sounds across 10 material sets (glass, soft, mechanical, wood) |
| [sonics](https://github.com/peetzweg/sonics) | Any web | MIT | `npm i sonics` | 3 kB zero-dep tactile switch-click synthesizer with serializable presets |
| [use-sound](https://github.com/joshwcomeau/use-sound) | React | MIT | `npm i use-sound` | Canonical <1 kB React hook for UI audio sprites and pitch-shifted feedback |
| [Kenney Interface Sounds](https://kenney.nl/assets/interface-sounds) | Web, iOS, macOS, RN | CC0 | Download | 100 crisp CC0 clicks, snaps, confirms and transitions with zero attribution |
| [Cuelume](https://github.com/skavinvarnan/cuelume) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/skavinvarnan/cuelume` | Synthesizes 989 subtle UI sounds live via AVAudioEngine with zero bundled audio assets |
| [Haptica](https://github.com/efremidze/Haptica) | iOS (Swift) | MIT | SwiftPM: `https://github.com/efremidze/Haptica` | Expressive CoreHaptics `.ahap` playback, semantic styles and string-notation rhythm DSL |
| [FeedbackEffect](https://github.com/mergesort/FeedbackEffect) | iOS (Swift) | MIT | SwiftPM: `https://github.com/mergesort/FeedbackEffect` | Pairs iOS system/custom sound effects and haptic feedback behind one protocol API |
| [TuneHaptics](https://github.com/jeremielim/tune-haptics) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/jeremielim/tune-haptics` | `#if DEBUG` on-device iPhone CoreHaptics timeline tuner that writes tuned `.ahap` files back |
| [Tactile Loom](https://github.com/FfszHy/Tactile-Loom) | iOS, Web | Check repo | Copy-paste | Material sound+haptic sampler (clay, glass, walnut) and browser WAV-to-AHAP editor |
| [Pulsar iOS](https://github.com/software-mansion-labs/pulsar-ios) | iOS (Swift) | MIT | SwiftPM: `https://github.com/software-mansion-labs/pulsar-ios` | Software Mansion CoreHaptics SDK for timeline envelopes and live gesture-driven modulation |
| [Expo Haptics](https://docs.expo.dev/versions/latest/sdk/haptics) | React Native / Expo | MIT | `npx expo install expo-haptics` | Zero-config Taptic Engine impact, selection and notification haptics respecting system state |

---

## 20. Live Prototyping, Variant Switchers & Motion Tuners

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [DialKit](https://github.com/joshpuckett/dialkit) | React, Vue, Svelte, Solid, Web | MIT | `npm i dialkit` | Zero-dep floating live spring, easing and parameter tuner with built-in version compare |
| [DialKit for iOS](https://github.com/mikelikesdesign/dialkit-ios) | iOS, macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/mikelikesdesign/dialkit-ios` | SwiftUI spring/transition tuner, iterations gallery and Save Changes source write-back |
| [Dialkit macOS](https://github.com/mikelikesdesign/dialkit-macos) | macOS, iOS Simulator (SwiftUI) | MIT | SwiftPM: `https://github.com/mikelikesdesign/dialkit-macos` | Streams `#if DEBUG` Simulator/Preview SwiftUI parameters to a Mac companion window |
| [@iterbar/react](https://www.npmjs.com/package/@iterbar/react) | React, Next | MIT | `npm i @iterbar/react` | Zero-wrapper in-place variant switcher using `<template>` boundaries and clean remounts |
| [visual-riffs](https://tympanus.net/codrops/discover/visual-riffs) | React, Next, Web | MIT | `npx visual-riffs init` | Floating version coin, timeline scrubber and isolated branching takes for prototypes |
| [PixzlSwiftLens](https://github.com/Pixzl/PixzlSwiftLens) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/Pixzl/PixzlSwiftLens` | `#if DEBUG` SwiftUI modifier pattern verified to compile to zero symbols in Release |
| [TweakIt](https://github.com/warpling/TweakIt) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/warpling/TweakIt` | Declarative SwiftUI parameter tweak panel triggered by two-finger double-tap |
| [Spices](https://github.com/framna-dk/spices) | iOS (SwiftUI/UIKit) | MIT | SwiftPM: `https://github.com/framna-dk/spices` | `@Spice` reflection debug menu and `.presentSpiceEditorOnShake` variant switcher |
| [Expo DevMenu](https://docs.expo.dev/versions/latest/sdk/dev-menu/) | React Native / Expo | MIT | `npx expo install expo-dev-menu` | Native shake/three-finger dev menu hooks for `__DEV__`-only prototype variant switchers |

---

## 21. State, Styling, Auth & Theme Utilities

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [zustand](https://zustand.docs.pmnd.rs) | React | MIT | `npm i zustand` | Simple, unboilerplated client state management |
| [clsx](https://github.com/lukeed/clsx) | Any JS/TS | MIT | `npm i clsx` | Ad-hoc conditional `className` composition |
| [cva](https://cva.style) | Any JS/TS + Tailwind | Apache-2.0 | `npm i class-variance-authority` | Type-safe, variant-driven Tailwind component APIs (`size`, `intent`, `state`) |
| [next-themes](https://github.com/pacocoursey/next-themes) | Next.js / React | MIT | `npm i next-themes` | Dark/light theme switching with zero flash on load |
| [nuqs](https://nuqs.dev) | Next.js / React | MIT | `npm i nuqs` | Type-safe URL query state for filters, tabs, and pagination |
| [Better Auth UI](https://better-auth-ui.com) | React, Tailwind | MIT | `npx shadcn@latest add @better-auth-ui/<item>` | Drop-in shadcn sign-in, sign-up, and account settings views for Better Auth |
| [NativeWind](https://www.nativewind.dev) | React Native / Expo | MIT | `npm i nativewind` | Tailwind styling engine for React Native |

---

## 22. Registry Directories, MCPs & Agent Discovery Hubs

When none of the picks above has a niche component, search these directories and agent-native MCP/`llms.txt` hubs before building from scratch:

| Hub | Platform | URL | What it indexes |
|-----|----------|-----|-----------------|
| [shadcn Registry Directory](https://ui.shadcn.com/docs/directory) | React / Tailwind | `https://ui.shadcn.com/r/registries.json` | Official live index of 740+ third-party shadcn registries (`npx shadcn@latest mcp init`) |
| [registry.directory](https://registry.directory) | React / Tailwind | https://registry.directory | OpenAPI 3.1 & visual search engine (`items.json`, `directory.json`) across public shadcn registries |
| [60fps.design MCP & llms.txt](https://60fps.design/llms.txt) | iOS, Android, SwiftUI | `https://60fps.design/mcp` | Shipped mobile motion clips, 116 filter slugs (`/shots/filter`) and 263 SwiftUI snippets (`/snippets`) |
| [Open UI (21ar/open-ui)](https://github.com/21ar/open-ui) | iOS, Mobile, Web | https://github.com/21ar/open-ui | MIT machine-readable index (`guides/index.json`) of 2,400+ app interactions with keyframe delta tables |
| [MotionBook](https://github.com/younatics/MotionBook) | iOS (SwiftUI/UIKit) | `https://raw.githubusercontent.com/younatics/MotionBook/master/catalog.json` | Weekly-refreshed index (`catalog.json` + `llms.txt`) of 113 iOS motion and transition libraries |
| [21st.dev](https://21st.dev) | React / Tailwind | https://21st.dev | Community marketplace and MCP of individual animated React/Tailwind components (check license per item) |
| [awesome-shadcn-ui](https://github.com/birobirobiro/awesome-shadcn-ui) | React / Tailwind | https://github.com/birobirobiro/awesome-shadcn-ui | Community-curated list of shadcn registries, blocks, and tooling |
| [Swift Package Index](https://swiftpackageindex.com) | Apple (Swift) | https://swiftpackageindex.com | Searchable index of SwiftUI/AppKit packages with platform & license badges |
| [React Native Directory](https://reactnative.directory) | React Native / Expo | https://reactnative.directory | Curated directory of RN/Expo libraries with New Architecture compatibility |
| [React Aria MCP](https://react-aria.adobe.com/ai) | React | `npx @react-aria/mcp@latest` | Official Adobe MCP for exact accessibility, keyboard and focus-management contracts |
| [Easing Wizard MCP](https://easingwizard.com) | Any web | `npx @easingwizard/mcp-server` | Physics-accurate CSS `linear()` and `cubic-bezier()` curve generator over MCP |
| [threejs-devtools-mcp](https://github.com/DmitriyGolub/threejs-devtools-mcp) | WebGL / Three.js | `npx threejs-devtools-mcp` | 69 live browser scene, shader, material and frame-rate inspection tools over MCP |
| [Detent](https://github.com/TomAs-1226/Detent) | SwiftUI, Web, Compose | https://github.com/TomAs-1226/Detent | ~110 sourced spring/momentum presets (`knowledge/presets.json`) with CLI and MCP server |

---

## 23. Enterprise Design Systems (Platform-Specific Only)

Use only when building for or integrating with that specific ecosystem:

| Library | Platform | License hint | Package or SDK | Best for |
|---|---|---|---|---|
| [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines) | iOS, macOS | Apple SDK | Guidance | Apple platform design conventions |
| [Material 3](https://m3.material.io/) | Android, React | Check adapter | `androidx.compose.material3:material3` / `@mui/material` | Google design system |
| [Fluent UI](https://react.fluentui.dev/) | React | MIT | `@fluentui/react-components` | Microsoft applications |
| [Carbon](https://carbondesignsystem.com/) | React | Apache-2.0 | `@carbon/react` | IBM applications |
| [Polaris Web Components](https://shopify.dev/docs/api/app-home/polaris-web-components) | Web | Check terms | Shopify SDK | Shopify app home |
| [Primer](https://primer.style/) | React | MIT | `@primer/react` | GitHub applications |
| [Lightning](https://www.lightningdesignsystem.com/) | Web | BSD-3 | `@salesforce-ux/design-system` | Salesforce applications |
| [Spectrum](https://react-spectrum.adobe.com/) | React | Apache-2.0 | `@adobe/react-spectrum` | Adobe applications |

## 24. Specialist controls and motion

| Library | Platform | License hint | Package or SDK | Best for |
|---|---|---|---|---|
| [Ariakit](https://ariakit.com) | React | MIT | `@ariakit/react` | Accessible combobox, command menu and dialog with shared state |
| [Floating UI](https://floating-ui.com) | Web | MIT | `@floating-ui/dom` | Tooltip and popover collision positioning. Supply semantics and focus separately |
| [Angular CDK](https://material.angular.dev/cdk/categories) | Angular | MIT | `@angular/cdk` | Overlay, focus trap, virtual scroll and drag behavior under custom styles |
| [Angular Material](https://material.angular.dev) | Angular | MIT | `@angular/material` | Material date picker, table and dialog for existing themed apps |
| [Web Awesome](https://webawesome.com/) | Web | MIT core | `@awesome.me/webawesome` | Web components for plain HTML forms and dialogs. Check shadow parts |
| [Ionic](https://ionicframework.com/) | Web | MIT | `@ionic/core` | Mobile navigation, action sheets and gestures in an Ionic app |
| [Mantine Dates](https://mantine.dev/dates/getting-started/) | React | MIT | `@mantine/dates` | Date range picker and calendar for Mantine forms |
| [TanStack Virtual](https://tanstack.com/virtual) | React, Vue, Solid, Svelte | MIT | `@tanstack/react-virtual` or framework adapter | Headless virtualized rows and variable height grids |
| [Resizable Panels](https://react-resizable-panels.vercel.app/) | React | MIT | `react-resizable-panels` | Split pane, keyboard resize and collapsible sidebar |
| [Embla](https://www.embla-carousel.com) | React, Vue, Svelte, Vanilla | MIT | `embla-carousel-react` or adapter | Swipe carousel with custom controls and snap behavior |
| [Pragmatic drag and drop](https://atlassian.design/components/pragmatic-drag-and-drop/) | Web | Apache-2.0 | `@atlaskit/pragmatic-drag-and-drop` | Drag between lists or trees. Provide keyboard move actions |
| [Svelte Flow](https://svelteflow.dev) | Svelte | MIT | `@xyflow/svelte` | Node graph editor with pan, zoom and custom ports |
| [MapLibre GL](https://maplibre.org/) | Web | BSD-3 | `maplibre-gl` | Interactive vector maps. Check tile terms separately |
| [wavesurfer.js](https://wavesurfer.xyz) | Web | BSD-3 | `wavesurfer.js` | Audio waveform, timeline, regions and seek interaction |
| [React Easy Crop](https://ValentinH.github.io/react-easy-crop/) | React | MIT | `react-easy-crop` | Avatar image crop, rotation and zoom |
| [Motion for Vue](https://github.com/motiondivision/motion-vue) | Vue | MIT | `motion-v` | Vue animation for layout, spring gestures and exit transitions |
| [VueUse Motion](https://github.com/vueuse/motion) | Vue | MIT | `@vueuse/motion` | Directive and composable animation variants |
| [Anime.js](https://animejs.com) | Web | MIT | `animejs` | SVG path motion, stagger and synchronized timelines |
| [Svelte transitions](https://svelte.dev/docs/svelte/transition) | Svelte | Built-in | `svelte/transition` | Built-in animation for keyed lists, crossfade and enter or exit transitions |
| [View Transitions](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API) | Web | Built-in | Browser API | Shared element navigation animation with feature detection |
| [React Native Paper](https://callstack.github.io/react-native-paper) | React Native / Expo | MIT | `react-native-paper` | Material forms, dialogs, tabs, dropdown menus and snackbars |
| [Gorhom Bottom Sheet](https://gorhom.dev/react-native-bottom-sheet/) | React Native / Expo | MIT | `@gorhom/bottom-sheet` | Gesture driven drawer with snap points and nested scrolling |
| [Gesture Handler](https://docs.swmansion.com/react-native-gesture-handler/) | React Native / Expo | MIT | `react-native-gesture-handler` | Pan, pinch, swipe and competing native gestures |
| [FlashList](https://shopify.github.io/flash-list/) | React Native / Expo | MIT | `@shopify/flash-list` | Virtualized list and feed with recycled rows. Reset item state on reuse |
| [React Native Skia](https://github.com/Shopify/react-native-skia) | React Native / Expo | MIT | `@shopify/react-native-skia` | Canvas drawing, shaders and animated paths |
| [Compose Animation](https://developer.android.com/develop/ui/compose/animation/introduction) | Android (Compose) | Built-in | `androidx.compose.animation` | Visibility, content transitions and interruptible spring motion |
| [Compose Foundation](https://developer.android.com/develop/ui/compose/layouts/pager) | Android (Compose) | SDK | `androidx.compose.foundation` | Swipe gestures, carousel, pager and lazy lists. Compose table rows with aligned columns |
| [AppKit NSAnimationContext](https://developer.apple.com/documentation/appkit/nsanimationcontext) | macOS | Apple SDK | AppKit | Coordinate native window and view animation |
| [UIKit UIViewPropertyAnimator](https://developer.apple.com/documentation/uikit/uiviewpropertyanimator) | iOS | Apple SDK | UIKit | Interactive gesture progress, scrubbing and reversing animation |

| Library | Platform | License hint | Package or SDK | Best for |
|---|---|---|---|---|
| [react-markdown](https://github.com/remarkjs/react-markdown) | React | MIT | `react-markdown` | Markdown rendering with custom elements. Check raw HTML and URL handling |
| [Vue Sonner](https://github.com/xiaoluoboding/vue-sonner) | Vue | MIT | `vue-sonner` | Toast notifications |
| [Svelte Sonner](https://github.com/wobsoriano/svelte-sonner) | Svelte | MIT | `svelte-sonner` | Toast notifications |
| [Vaul Svelte](https://github.com/huntabyte/vaul-svelte) | Svelte | MIT | `vaul-svelte` | Bottom sheet and drawer gestures |
| [shadcn-vue Command](https://www.shadcn-vue.com/docs/components/command) | Vue | Check item | Registry | Searchable command palette |
| [shadcn-svelte Command](https://www.shadcn-svelte.com/docs/components/command) | Svelte | Check item | Registry | Searchable command palette |
| [SwiftUI TabView](https://developer.apple.com/documentation/swiftui/tabview) | iOS | Apple SDK | Built-in | Paged carousel and tabs |

---

## 25. Motion & Interaction Craft Labs and Design References

Browse and inspect these for real-app motion references, interaction physics, visual direction and copyable craft studies before picking or prototyping components. They supply references, timing breakdowns or open studies rather than npm packages unless noted. Study a reference, then adapt it onto the project's own primitives and tokens.

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [60fps](https://60fps.design) | iOS, Android, SwiftUI | Free browse + Pro MCP | Browse (`/shots/filter`, `/snippets`, `/llms.txt`) or MCP | Premier mobile UI animation library: 116 interaction/effect filters, timing breakdowns and 263 brand-stripped SwiftUI snippets |
| [Open UI (21ar/open-ui)](https://github.com/21ar/open-ui) | iOS, Mobile, Web | MIT | Inspect (`guides/index.json`) | Machine-readable open archive of 2,400+ real app interactions with sampled keyframe delta tables |
| [Ripplix](https://www.ripplix.com/platform/mobile-app) | iOS, Android, Web | Free browse | Browse (`/platform/mobile-app`, `/platform/website`) | 7,000+ real mobile and web micro-animations and transitions from shipped apps |
| [Page Flows](https://pageflows.com/ios/) | iOS, Android, Web | Subscription | Browse (`/ios/`, replaces Screenlane) | 2,000+ annotated video screen recordings of end-to-end iOS and web user flows |
| [Mobbin](https://mobbin.com) | iOS, Android, Web | Subscription | Browse or MCP | Real app screens and user flows by pattern (onboarding, paywall, settings, animation) |
| [Refero](https://refero.design) | Web, iOS | Subscription | Browse or MCP | Real product UI and UX patterns; [Refero Styles](https://styles.refero.design) extracts design styles for agents |
| [Rauno Freiberg Craft](https://rauno.me/craft) | Web, iOS | Free browse | Browse (`/craft`, `/craft/interaction-design`) | Gold-standard design-engineer interaction lab: Exclusion Tabs, Wheel Input, Flashlight Tabs and Invisible Details essays |
| [animations.dev & emilkowal.ski](https://animations.dev) | Web, CSS, Motion | Free essays + Course | Browse (`animations.dev`, `emilkowal.ski/ui`) | Production motion craft curriculum and essays on restraint, frequency gating, springs and clip-path |
| [jakub.kr & Interfaces](https://jakub.kr) | Web, React, Motion | Free browse | Browse (`/work/shared-layout-animations.md`) | Interactive demos and `.md` teardowns on blur exits, gesture physics, layoutId traps and OKLCH |
| [paco.me/craft](https://paco.me/craft) | Web, CSS, React | Free browse | Browse (`/craft/tabs`, `/craft/ios-menu`, `/craft/command`) | Benchmark implementations of Stripe, Linear, iOS and macOS interactions using web platform primitives |
| [Devouring Details](https://devouringdetails.com) | Web, React | Paid + Free notes | Browse (`devouringdetails.com`) | 23 interactive design-engineering chapters and playable React craft prototypes |
| [userinterface.wiki](https://www.userinterface.wiki) | Web, React, Motion | MIT | Browse or Inspect (`github.com/raphaelsalaja/userinterface-wiki`) | Open-source technical teardowns of Motion presence, icon morphing, Web Audio and modern CSS |
| [Motion Craft Lab](https://adonis0123.github.io/motion-craft-lab/) | React, Motion | MIT | Browse (`#demo-01`..`#demo-16`, 0.4x slow-mo) | 16 interactive React+Motion micro-interaction studies with physics-accurate 0.4x slow-motion inspector |
| [UI Motion](https://uimotion.fyi) | Web, React, CSS | Free browse | Browse (`#patterns-grid`) | 30+ decoded Linear, Stripe, Notion and iOS micro-interactions with CSS/React/Motion code |
| [AIDevLib Motion Gallery](https://aidevlib.com/en/motion) | Web, React, Motion | Free browse | Browse (`/en/motion`) | 36 interactive motion exhibits with exact spring/timing specs and good-vs-bad comparisons |
| [craft.mxkaske.dev](https://craft.mxkaske.dev) | React, Tailwind | MIT | Browse (`.md` source pages) | Production React + cmdk wheel pickers, mention editors and faceted tables with markdown source |
| [uilabs](https://www.uilabs.dev) | Web, React | Free browse | Browse | Mariana Castilho's experimental tactile stateful prototypes and morphing toolbars |
| [Selena Craft](https://selena.ink/craft) | iOS, Web | Free browse | Browse (`0.08x` slow-mo & X-Ray mode) | 6 reverse-engineered iOS physics studies (Control Center capsule, Dynamic Island, spring sheet) |
| [WWDC18 Designing Fluid Interfaces](https://developer.apple.com/videos/play/wwdc2018/803/) | iOS, macOS | Apple SDK | Guidance | Canonical Apple spec for continuous touch tracking, velocity spring projection and interruptibility |
| [MotionBook](https://github.com/younatics/MotionBook) | iOS (SwiftUI/UIKit) | MIT | Browse (`catalog.json`, `llms.txt`) | Weekly-refreshed index of 113 iOS motion, transition and indicator libraries |
| [MetalForge](https://metalforge.xyz/effects/orb-glass-liquid) | iOS, macOS (SwiftUI/Metal) | Free browse | Web app export | Interactive `[[stitchable]]` Metal liquid-glass shader editor exporting `.metal` + SwiftUI |
| [metal.graphics](https://metal.graphics) | iOS, macOS (SwiftUI/Metal) | Free browse | Browse (`/app` node editor) | 10-chapter SwiftUI Metal shader curriculum and 99-node visual MetalGraph code generator |
| [Metallurgy](https://github.com/raphaelsalaja/metallurgy) | iOS, macOS (SwiftUI/Metal) | MIT | Clone and open | SwiftUI Metal shader playground pairing a shader gallery with live uniform sliders |
| [Detent](https://github.com/TomAs-1226/Detent) | SwiftUI, Web, Compose | MIT | Inspect (`knowledge/presets.json`, MCP) | ~110 sourced analytic spring, momentum and rubber-banding presets with interactive lab and MCP |
| [Scroll-driven Animations](https://scroll-driven-animations.style) | Any web | Free browse | Browse (`/demos/<demo>/css/`) | Bramus reference gallery for off-main-thread native CSS `scroll()` and `view()` timelines |
| [Easing Wizard](https://easingwizard.com) | Any web | MIT | Browse or MCP (`@easingwizard/mcp-server`) | Interactive CSS `linear()` and `cubic-bezier()` spring generator with REST API and MCP |
| [easing.tools](https://easing.tools) | Any web | MIT | Browse | Scores easing and spring curves across 11 UI scenarios with Apple HIG and M3 references |
| [regards.design](https://www.regards.design/interactions) | Web | Free browse | Browse (`/interactions`) | 430+ real web interactions searchable by trigger, element, motion, feel and speed |
| [Landing.love](https://www.landing.love) | Web | Free browse | Browse or MCP (`/mcp/`) | 2,378 animated, WebGL and 3D websites recorded as full-page desktop and mobile videos |
| [MaxiBestOf](https://maxibestof.one) | Web | Free browse | Browse or MCP (`/mcp`) | Daily web inspiration indexing page sections and exact typography alongside an agent MCP |
| [Minimal Gallery](https://minimal.gallery/tag/animation/) | Web | Free browse | Browse (`/tag/animation/`) | Restrained, typography-led functional minimalism and non-gimmicky web motion archive |
| [Dark.design](https://www.dark.design) | Web | Free browse | Browse | High-craft dark-surface contrast, specular borders and subtle motion references |
| [Make It Animated](https://makeitanimated.dev) | React Native / Expo | Freemium | Browse (`/animations`) | 100+ annotated Expo/RN motion studies (Shopify morphing headers, Linear search, App Store blur) |
| [Reactiive Demos](https://reactiive.io/demos) | React Native / Expo | MIT | Browse or Inspect (`github.com/enzomanuelmangano/demos`) | 110+ open-source Reanimated, Gesture Handler and Skia 120fps mobile animation studies |
| [Keyframer.dev](https://keyframer.dev) | React Native / Expo | Freemium | Browse or MCP (`api.keyframer.dev/mcp`) | 150+ Reanimated v4 and Skia shader recipes with browser timeline editor and on-device inspector |
| [Land-book](https://land-book.com) | Web | Free browse | Browse | Landing page inspiration |
| [Recent Design](https://recent.design) | Web | Free browse | Browse (now also hosts former godly.website) | Daily curated award-level web design and motion inspiration |
| [Landdding](https://landdding.com) | Web | Free browse | Browse | Landing page examples |
| [Wonderlist](https://wonderlist.design) | Web, Figma | Paid | Download | Premium full Figma designs |
| [Motionin](https://motionin.design) | Web | Check terms | Browse | Interactive web sections and motion design inspiration |
| [Vibrant Design](https://vibrant.design) | Web | Free browse | Browse | Curated websites, UI shots and interactions |
| [Inspora](https://inspora.design) | Web | Free browse | Browse | Web and visual design inspiration |
| [Collect UI](https://collectui.com) | Web | Free browse | Browse | UI inspiration sorted by component category |
| [Navbar Gallery](https://navbar.gallery) | Web | Free browse | Browse | Navbar and header inspiration |
| [Footer Design](https://footer.design) | Web | Free browse | Browse | Footer inspiration |
| [CTA Gallery](https://cta.gallery) | Web | Free browse | Browse | Call-to-action section inspiration |
| [Supahero](https://supahero.io) | Web | Free browse | Browse | Hero section inspiration |
| [Inspolanding](https://inspolanding.design) | Web | Free browse | Browse | Landing page design inspiration |
| [Details](https://www.details.so) | Web | Free + Pro | Browse | Heroes, footers, page transitions, preloaders and micro-interactions from top sites, for humans and agents |
| [Interface Lineage](https://interfacelineage.com) | Web, iOS, macOS | Free browse | Browse | Historic interface patterns and how they work |
| [UI Moments](https://github.com/guanmo-ai/ui-moments) | Web | MIT | Clone and open | Hands-on gallery of 300+ interactive controls and motion studies (switches, dials, hold to confirm) |
| [AI for UI Interaction Lab](https://aiforui.dev/lab) | Web | Free browse | Browse | Emil Kowalski's interaction studies and [UI vocabulary](https://aiforui.dev) |
| [Orb Library](https://orb-library.raksha.design) | Web | Free browse | Browse | Weekly-updated orb and glow visual references by material |
| [Raivcoo](https://www.raivcoo.com) | Web | Free browse | Browse | Motion design references |
| [Deck Gallery](https://deck.gallery) | Web | Free browse | Browse | Presentation and slide design inspiration |
| [Reelfolio](https://reelfolio.io) | Web | Free browse | Browse | Animated project showreels |
| [Lowkey](https://lowkey.so) | Web | Free browse | Browse | 100+ viral launch videos split into hook, demo, proof and CTA |
| [posts.design](https://posts.design) | Web | Free browse | Browse or MCP | Social media post design inspiration with agent skills |
| [Fontinlogo](https://fontinlogo.com) | Web | Free browse | Browse | Fonts behind well-known logos |
| [Iconly Design](https://iconly.design) | iOS, Web | Free browse | Browse | App, game and web app icon gallery |
| [Checklist Design](https://checklist.design) | Web | Free browse | Browse | Design checklists so states and details are not missed |
| [Inspicado](https://inspicado.com) | Web, iOS | Check terms | Browse | Study how successful apps are built |
| [Designeer](https://designeer.xyz) | Web | Free browse | Browse | Design engineering inspiration, resources and tools |
| [Taste Labs](https://tastelabs.com) | Web | Check terms | API | Taste Search API over aesthetic web references for agents |
| [Better Design](https://better-design.com) | Web, React | Open source | `npx skills add marvkr/better-design` | MCP and shadcn registry of 31 design systems with tokens and UI rules inspired by Apple, Stripe, Linear and Vercel |
| [beUI Brand](https://beui.dev/brand) | Web | Check terms | Read [brand.md](https://beui.dev/brand.md) | Example design system (type, radius, size, motion tokens) to adapt for an agent |
| [TypeUI](https://www.typeui.sh) | Web | Check terms | MCP | Design skills, prompts, brand kits and a shared design system over MCP |
| [Relume](https://www.relume.io) | Web, Figma | Free + paid | Browse | Sitemap and wireframe-first site building with a large section library |
| [v0 Templates](https://v0.app/templates) | React | Per template | Browse | Community app and site templates |
| [Coolors](https://coolors.co) | Web | Free | Browse | Color palette generation |
| [Easings](https://easings.net) | Web | Free | Browse | Easing curve reference with CSS values |
| [Recraft](https://www.recraft.ai) | Web | Paid | Web app | AI vector graphics and illustrations |
