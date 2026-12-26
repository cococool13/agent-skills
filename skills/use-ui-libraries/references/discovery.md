# Search beyond a library name

Split the request into the semantic control, interaction and visual treatment. For “a floating island that expands into search”, search for command dialog, combobox and shared layout separately. A demo can show the transition while the local dialog keeps focus management.

## Where to look

| Target | First source | Expand when coverage is weak |
|---|---|---|
| Web | Local stories, exports, installed types, framework docs | [npm](https://www.npmjs.com/), framework adapter repos, [Web Components](https://www.webcomponents.org/), browser primitives |
| shadcn | Project components.json, aliases, base, theme and configured registries | [Directory](https://ui.shadcn.com/docs/directory), [registry.directory](https://registry.directory/), [21st.dev](https://21st.dev/) for visual leads |
| Apple | SDK symbols and availability for each target, Package.resolved | [Swift Package Index](https://swiftpackageindex.com/), tagged examples, platform-specific issues |
| Expo / RN | Expo SDK compatibility, existing native modules | [React Native Directory](https://reactnative.directory/), package peer ranges, architecture and development build requirements |
| Compose | Version catalog, BOM and SDK constraints | [AndroidX releases](https://developer.android.com/jetpack/androidx/releases), [Maven Central](https://central.sonatype.com/), sample app for the matching release |
| Other stacks | Framework's native control set and package index | [pub.dev](https://pub.dev/) for Flutter, [NuGet](https://www.nuget.org/) for .NET, [crates.io](https://crates.io/) for Rust |

Search public terms only. Try “framework + behavior + constraint” such as “Vue combobox virtualized IME” or “SwiftUI macOS inspector split view persisted width”. Follow a directory lead to the maintainer, released source, tests and migration notes. Inspect unresolved issues for the hard case. If offline, use local sources and name the remaining uncertainty.

## Decide with evidence

1. Eliminate mismatched platforms, unsupported versions, incompatible licensing, missing accessibility behavior or dependencies forbidden by the project. Verify the specific export and adapter at the resolved version. A website showing a next release can mislead.
2. For close candidates, try the smallest example in the real theme with the hardest state, such as a nested popover in a scrolling dialog. Compare overrides, new dependencies, shipped code, maintenance and escape hatches. Measure build output when bundle cost drives the choice.
3. Favor the least disruptive fit. When asked for a comparison, give the deciding observation for each finalist and link the exact component source. Otherwise surface only the choice and material tradeoff.

## Registry intake

Read the project's pinned CLI help for supported inspection or diff commands. If unavailable, inspect the public item JSON and linked items as text. Resolve registry dependencies recursively, tracking visited items. Review target paths, existing file collisions, dependency scripts, CSS resets, providers, external requests, asset rights and environment requirements. Never open credential files. Reject unexpected writes outside the target. Keep the original wrapper when a block would replace shared primitives. Review generated changes before accepting them and retain upstream identity and notices for copied code.

## Compatibility before installing

- **Registry and CSS** — compare the target's components.json style, aliases, icon library, Tailwind configuration and registry names with the actual imports in shared controls. Inspect app and workspace UI manifests separately. Check the resolved Tailwind major, theme declarations, animation utilities and generated CSS. A snippet expecting HSL channels can invalidate a token that already contains a complete color. Map it to a semantic variable and inspect the computed color and transition.
- **Overlay dependencies** — compare the item's underlying primitives with the host's. When a block introduces a second dialog system, first try its visual treatment on the existing dialog. Inspect changes to global styles and shared components. Exercise nested focus, Escape, inert content and scroll restoration before adopting a second system.
- **Expo and React Native** — check the resolved SDK, architecture, native modules in the installed client, root providers, gesture handler, worklet setup and plugin order against the chosen version. Identify whether the change needs a new native build. Avoid regenerating native projects for a visual experiment.
- **Apple and Android** — check the minimum OS and SDK equivalents first. For Swift packages check the resolved revision, tools version, actor isolation and Sendable diagnostics under the project's concurrency settings. Gate newer APIs with availability checks and exercise the fallback. For Compose check the version catalog, BOM, Kotlin compatibility and minimum SDK.
