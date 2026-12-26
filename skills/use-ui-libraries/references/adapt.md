# Fit a component to its host

## Trace a neighbor

Pick the closest shipped screen with the same density and interaction. Read one usage, its implementation, theme and tests. Identify which layer owns state, actions, styling, animation, analytics and focus. Keep the public interface stable when replacing internals.

| From the example | Map into the project | Check |
|---|---|---|
| Provider, reset, global CSS | Existing theme, scoped slot styles, local variant | Other screens unchanged, portal inherits theme |
| Demo colors and shadows | Semantic surface, content, border, focus and elevation tokens | Dark mode, increased contrast, disabled and selected |
| Display type, spacing, icons | Neighbor's text style, baseline, padding, optical icon size and hit area | Long translation, text scaling, RTL and narrow width |
| Mock arrays and callbacks | Real IDs, controlled value, validation, routing and persistence | Empty, pending, stale response, failure, retry and cancel |
| Animation preset | Local duration, easing or spring and accessibility preference | Interrupt, reverse, remount and reduced motion |

Prefer a supported slot, style API or modifier. Edit owned source when appropriate. Add an adapter when it isolates real differences such as data types or platform behavior. Avoid a pass-through wrapper for every import. Keep design-specific styling outside vendor internals. If overriding private selectors or replacing most of the behavior, reconsider a headless primitive.

## Worked example — searchable assignee

The product stores an optional user ID. The demo stores the selected label. Keep the ID as the source of truth and the search string separate. Resolve the selected label even when its row is outside the filtered page. Use stable IDs for options with identical names. Forward the existing field's name, ref, description, error association and disabled state. Preserve the primitive's option props and active descendant.

Compose the trigger from the project's input and avatar styles. Match the menu's row height and focus treatment. Mount the popup inside the correct modal boundary. Check clipping and touch scrolling. During IME composition, Enter must leave selection alone. Type quickly enough to reverse response order. Escape should close the popup first, then the parent dialog. Submit, clear, reset and check the saved ID.

## Platform checks

- **Web** — keep server markup deterministic. Isolate browser-only code to the smallest client boundary. Check hydration, portals, stacking, nested scroll locks and focus return. Merge handlers and refs through supported composition APIs. Avoid nested interactive elements. For Astro, consider whether the interaction needs a hydrated island.
- **Apple** — keep bindings, stable view identity, system roles, keyboard commands and undo. Style a real control. Use environment values for color, type and motion. Check availability per target, including Mac window resizing and pointer focus. A UIKit or AppKit bridge must remove observers and avoid writing changes back in a loop.
- **RN / Expo** — respect safe areas, keyboard insets, accessibility actions and Android Back. Check gesture roots and native dependencies before promising Expo Go support. Reset per-item transient state when a list recycles rows.
- **Compose** — hoist state, use stable item keys and preserve modifier order, semantics and minimum touch targets. Test restoration, Back dismissal and nested scrolling.

For a drag-only demo, add move actions usable by keyboard and assistive technology. For a chart, preserve exact values in an accessible summary or table. For a carousel, keep manual controls and a way to pause automatic movement.

## Integration checks that catch silent failures

- **Nested overlays** — open the popup inside the real dialog. Click a result, repeat with arrows and Enter, then dismiss each layer separately. If a portal lands in inert content, use the primitive's supported portal container inside the active layer. Raising z-index alone cannot restore interaction.
- **Forms** — inspect the submitted FormData for one value per intended field. Avoid duplicating a library's hidden input. Keep controlled values consistent from first render through reset. Forward blur and confirm touched state, validation and disabled-field behavior.
- **Server rendering** — use a stable initial render for theme, window size and motion preferences. Prefer CSS media queries for presentation. Keep event handlers and nonserializable component constructors on the client side of a server boundary. Check hydration on a cold deep link.
- **Mac accessories** — open the menu-bar extra or panel while another app is active. Type into the first field, exercise shortcuts, dismiss and reopen. Verify key-window behavior and focus return without forcing activation for unrelated actions.
