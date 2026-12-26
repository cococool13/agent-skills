# Adapt motion by behavior

Identify what the user must see change, the trigger, the resting states, the reversible path and who owns completion. Inspect a sibling transition and the project's reduced-motion policy. Use its timing and displacement as the baseline.

| Need | Start here | Escalate when |
|---|---|---|
| Hover, press, focus, validation | CSS state selectors or native control feedback | A gesture continuously drives progress |
| Dialog, drawer, toast | Primitive's presence and transition hooks | Snap points or coordinated elements need physics |
| Tab indicator, list reorder, expanding detail | Stable identities, framework layout transition or FLIP | Shared geometry crosses containers or routes |
| Counter, streaming text | Native numeric transition or a number component | Updates outpace the transition. Coalesce visual changes and expose the current value |
| Scroll reveal, timeline | Visibility trigger or native scroll timeline with fallback | Multiple tracks need a shared playhead, seeking or reversal |
| Illustrated state, animated icon | System symbol effect or small SVG transition | Authored assets require a timeline player or interactive state machine |

Use an existing runtime first. Search the catalog for the missing capability. A visual sample may supply only the sequence and easing. Keep the app's own markup, assets and event model.

## Example — turn a side panel into a draggable sheet

1. Keep the existing dialog for a simple slide. For dragging, verify the sheet primitive supports the target scroll container, gesture axis, dismissal rules and keyboard. Keep one modal owner. Retain the title, close action, initial focus and return target.
2. Bind visibility to the route or parent state. Drive the panel from the primitive's progress and the scrim from the same progress. If the primitive already translates the panel, animate inner content separately. During direct dragging follow the finger without easing. On release let the primitive settle using velocity and position.
3. On reversal continue from the current presentation. Cancel stale completion work. Let the primitive manage unmount and focus restoration. Never gate saving or dismissal on a fixed timeout or an animation event that reduced motion may skip.
4. Try open → close → reopen before settling, scroll inside then drag from the top, cancel mid-gesture, rotate or resize, dismiss with Back or Escape, and remove the original trigger. Check for a stuck backdrop, hidden focus, scroll jumps and duplicate actions.

## Platform and performance

- **Web** — use CSS for state changes. For presence use the installed primitive's documented entry and exit attributes. Prefer transforms and opacity for movement. Snapshot geometry before writes for layout motion. Avoid broad transitions and permanent layer promotion. With reduced motion, remove travel, parallax, zoom and looping effects. Ensure final content is visible without JavaScript animation.
- **Apple** — scope animation to the changing value or transaction. Keep matched geometry identities stable. Use accessibilityReduceMotion to replace spatial changes with immediate updates or a subtle fade. Check AppKit and UIKit preferences when outside SwiftUI.
- **React Native** — keep per-frame gesture state off the React render loop. Check the installed gesture and animation runtime pair. Respect system motion preferences and cancel work on unmount.
- **Compose** — use state-driven transitions for discrete changes and interruptible animation for gesture settling. Respect the system duration scale. Confirm zero duration reaches the final state.

Pause offscreen or background work. Dispose listeners, timelines and frame loops on teardown. Test rapid input and reduced motion in the rendered flow. For visible jank, trace the same interaction before and after on the target device. Check long frames, layout, paint and repeated renders. Report measured evidence separately from simulation.

## Example — animate a sortable list

Separate the action from the response. A layout animation can show a new order but cannot decide where a dragged item belongs. Check whether the existing reorder primitive already animates displacement. Keep it in charge of row transforms. Animate a child for an independent highlight only if needed.

Keep the grabbed item's stable ID through filtering and virtualization. Commit the final order once on drop. On cancel or rejected persistence, restore the prior order and focus by ID. Provide move up and down actions, announce the final position and keep focus on the moved item. With reduced motion, preserve direct manipulation and the insertion cue while skipping settling effects. Test a keyboard move, touch scroll near the edge and a failed save.

## Runtime checks

- **Presence** — choose the primitive or the motion wrapper to own removal. With AnimatePresence, check whether the primitive unmounts before exit can run. Use a supported mount override only when coordinating removal explicitly. Verify the closed overlay releases pointer capture, focus and scroll locks even during reversal.
- **Runtime reuse** — match the host's import path and installed version before using a snippet from framer-motion or motion/react. Reuse the existing reduced-motion configuration. Check the bundle for a second runtime. For text that stretches during layout animation, try position-only movement and inspect transformed ancestors.
- **Virtualization** — let the virtualizer position recycled rows. Animate an inner element keyed to the item and cancel stale effects on reuse. On React Native, choose one layout animation system per subtree. Use the installed worklet runtime's supported bridge to commit settled state on the JS thread.
- **Verification** — in a Playwright test set `await page.emulateMedia({ reducedMotion: 'reduce' })` before navigation, then repeat with `'no-preference'`. Reverse the action during entry and assert final focus, visible content, usable background and one committed action. Check hydration warnings and uncaught errors. Use slowed playback to diagnose timing, then confirm at normal speed.
