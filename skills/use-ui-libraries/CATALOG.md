# Curated UI Component Library Catalog

Search with `scripts/find.py` or jump to a heading. Entries are leads. Check current support, exact package and item terms, required notices and the project's package manager before adoption. `scripts/verify.py` records what each install actually did in `verified.json`, and search prints it. After editing a row, run `verify.py <name>`. `MIT + CC` flags Commons Clause restrictions. Verify the exact item and attribution requirements.

---

## 1. Foundations & Unstyled Primitives

### Web (React / Next.js / Astro / Tailwind)

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [shadcn/ui](https://ui.shadcn.com) | React, Next, Vite, Astro | MIT | `npx shadcn@latest init` | Default copy-owned foundation on Radix or Base UI; full component set you restyle in place |
| [Base UI](https://base-ui.com) | React | MIT | `npm i @base-ui/react` | Accessible checkbox, combobox, dropdown menu, select, tabs, slider and tooltip with keyboard handling |
| [coss ui](https://coss.com/ui) | React, Tailwind | MIT | `npx shadcn@latest add @coss/<item>` | Production-tested Base UI copy-paste system from Cal.com; great for dense SaaS and settings UI |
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
| [FluidMenuBarExtra](https://github.com/lfroms/fluid-menu-bar-extra) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/lfroms/fluid-menu-bar-extra` | Fixes native `MenuBarExtra` popover animations, resize glitches, and highlight states. Archived; prefer MenuBarExtraAccess |
| [MenuBarExtraAccess](https://github.com/orchetect/MenuBarExtraAccess) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/orchetect/MenuBarExtraAccess` | Programmatic open/close state and `NSStatusItem` access for `MenuBarExtra` |
| [Settings](https://github.com/sindresorhus/Settings) | macOS (AppKit/SwiftUI) | MIT | SwiftPM: `https://github.com/sindresorhus/Settings` | Multi-pane native macOS Settings window with toolbar tabs |
| [SettingsAccess](https://github.com/orchetect/SettingsAccess) | macOS (SwiftUI) | MIT | SwiftPM: `https://github.com/orchetect/SettingsAccess` | Open the SwiftUI `Settings` scene cleanly from menu bar extras and non-view contexts |

---

## 5. Dialogs, Drawers, Popovers & Sheets

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Base UI Dialog & Popover](https://base-ui.com/react/components/dialog) | React | MIT | `npm i @base-ui/react` | Accessible modals, alert dialogs, popovers, and tooltips with proper focus trapping |
| [Base UI Drawer](https://base-ui.com/react/components/drawer) | React | MIT | `@base-ui/react` | Swipeable drawer or bottom sheet in a Base UI project. Check installed exports and snap points |
| [Vaul](https://vaul.emilkowal.ski) | React | MIT | `npm i vaul` | Tactile mobile bottom sheets and snap-point drawers with iOS-like drag physics |
| [shadcn/ui Dialog & Sheet](https://ui.shadcn.com/docs/components/dialog) | React, Tailwind | MIT | `npx shadcn@latest add button dialog sheet drawer popover` | Ready-to-restyle dialogs, side sheets, popovers, and Vaul drawers |
| [Motion Primitives](https://www.motion-primitives.com) | React, Tailwind, Motion | MIT | `npx shadcn@latest add @motion-primitives/morphing-dialog` | Shared element transitions for morphing dialogs and expanding popovers |
| [SwiftUI `.sheet` / `.inspector`](https://developer.apple.com/documentation/swiftui/view/sheet(ispresented:ondismiss:content:)) | iOS, macOS | Apple SDK | Built-in | Native bottom sheets, detents, popovers, alerts, and macOS/iPadOS inspectors |
| [Transmission](https://github.com/nathantannar4/Transmission) | iOS (SwiftUI) | BSD-2 | SwiftPM: `https://github.com/nathantannar4/Transmission` | Custom SwiftUI sheet presentations, card transitions, and interactive dismissals |
| [Popovers](https://github.com/aheze/Popovers) | iOS (SwiftUI) | MIT | SwiftPM: `https://github.com/aheze/Popovers` | Customizable SwiftUI popovers and anchored menus when native `.popover` is too rigid |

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

---

## 19. State, Styling, Auth & Theme Utilities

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

## 20. Registry Directories & Discovery Hubs

When none of the picks above has a niche component, search these directories before building from scratch:

| Hub | Platform | URL | What it indexes |
|-----|----------|-----|-----------------|
| [shadcn Registry Directory](https://ui.shadcn.com/docs/directory) | React / Tailwind | `https://ui.shadcn.com/r/registries.json` | Official live index of third-party shadcn-compatible registries with health scores |
| [registry.directory](https://registry.directory) | React / Tailwind | https://registry.directory | Visual search engine across tens of thousands of public shadcn registry items |
| [21st.dev](https://21st.dev) | React / Tailwind | https://21st.dev | Community marketplace of individual animated React/Tailwind components (check license per item) |
| [awesome-shadcn-ui](https://github.com/birobirobiro/awesome-shadcn-ui) | React / Tailwind | https://github.com/birobirobiro/awesome-shadcn-ui | Community-curated list of shadcn registries, blocks, and tooling |
| [Swift Package Index](https://swiftpackageindex.com) | Apple (Swift) | https://swiftpackageindex.com | Searchable index of SwiftUI/AppKit packages with platform & license badges |
| [React Native Directory](https://reactnative.directory) | React Native / Expo | https://reactnative.directory | Curated directory of RN/Expo libraries with New Architecture compatibility |

---

## 21. Enterprise Design Systems (Platform-Specific Only)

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

## 22. Specialist controls and motion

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

## 23. Design References & Inspiration

Browse these for visual direction, layout patterns and motion references before picking components. They supply screenshots, prompts or assets rather than installable code unless noted. Study a reference, then build with the project's own primitives.

| Library | Platform | License | Install / Pull | Best for |
|---------|----------|---------|----------------|----------|
| [Mobbin](https://mobbin.com) | iOS, Android, Web | Subscription | Browse or MCP | Real app screens and user flows by pattern (onboarding, paywall, settings) |
| [Refero](https://refero.design) | Web, iOS | Subscription | Browse or MCP | Real product UI and UX patterns; [Refero Styles](https://styles.refero.design) extracts design styles for agents |
| [Land-book](https://land-book.com) | Web | Free browse | Browse | Landing page inspiration |
| [Godly](https://godly.website) | Web | Free browse | Browse | Award-level website inspiration with motion |
| [Landdding](https://landdding.com) | Web | Free browse | Browse | Landing page examples |
| [Wonderlist](https://wonderlist.design) | Web, Figma | Paid | Download | Premium full Figma designs |
| [Motionin](https://motionin.design) | Web | Check terms | Browse | Interactive web sections and motion design inspiration |
| [60fps](https://60fps.design) | iOS, Android | Check terms | Browse | Mobile UI animation references |
| [Recent Design](https://recent.design) | Web | Free browse | Browse | Daily curated design inspiration |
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
