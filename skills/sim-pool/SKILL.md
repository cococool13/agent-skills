---
name: sim-pool
description: "Use before booting, building on, testing on, or driving any iOS simulator so at most 2 run machine-wide, or to pick a USB iPhone via Device MCP. Skip for creating/slimming sims (use slim-sim)."
---

# Simulator pool

Every agent gets an iOS simulator only through `~/.agents/skills/sim-pool/sim-pool`.
The pool is `pool.txt` (profile `../slim-sim/profile.json`). At most `SIM_POOL_CAP` (2) sims run machine-wide; extra callers wait for a slot.

## Commands

- **Shell work (tests, scripts, `just check`):** `sim-pool run -- <cmd>`. Sets `SIM_UDID` (`.ci/bin/ci-sim-lock` also delegates iOS simulator jobs here automatically). Set `SIM_POOL_SLIM_WATCH=1` when running `xcodebuild -parallel-testing-enabled YES` so dynamic clones are slimmed on boot.
- **MCP work (MobileBuildMCP, Device MCP, Xcode MCP):** start `sim-pool hold 60` in the background, read `SIM_UDID=` from output, pass that UDID to the tool (`simulatorId` / `device: <udid>`), then run `sim-pool release <udid>` when done (add `--shutdown` to skip warm keep; holds also auto-expire).
- **Health, status & maintenance:**
  - `sim-pool doctor` checks `pool.txt` UDIDs against `xcrun simctl list devices` (fast preflight in `run`/`hold`).
  - `sim-pool status` shows live/stale slots, warm idle sims, booted sims, and free RAM.
  - `sim-pool sweep` shuts down unowned leftovers and expired warm sims (`sim-pool sweep --all` shuts down warm sims too).
  - `sim-pool clean` deletes unavailable devices and runs `simslim disk-clean` on pool simulators.

## Warm pool

By default (`SIM_POOL_WARM_SECONDS=300`), after a run finishes, `sim-pool` uninstalls user apps and resets the keychain, then leaves the simulator booted for 5 minutes so back-to-back runs and MCP loops reuse it in ~50 ms (skipping cold boot). A singleton idle reaper shuts it down automatically once idle expires. Set `SIM_POOL_WARM_SECONDS=0` for immediate cold shutdown. Always re-seed app state per run.

## Fast Device MCP / MobileBuildMCP / Xcode MCP loops

- **Accessibility-first, not screenshot-first:** inspect UI via accessibility hierarchy / `describe-ui` / `accessibilityIdentifier` / hierarchy `hitPoints` instead of taking screenshots to guess coordinates; capture a screenshot only for final visual verification.
- **Jump straight to the screen:** use deep links (`xcrun simctl openurl "$SIM_UDID" ...`) or launch arguments (and `DISABLE_ANIMATIONS=1` when supported) instead of tapping through onboarding/navigation every iteration.
- **Build once, run many:** split `build-for-testing` / `test-without-building` (e.g. `WAIVE_SKIP_BUILD=1`) or `build` once + `launch_app` during iterative UI debugging.
- **Keep simulators headless:** never open `Simulator.app` GUI during automated runs (`simslim boot` / `xcrun simctl boot` runs headless with full Metal rendering).

## Never

- Create or clone a sim for a task.
- Boot a sim outside `pool.txt` (no Device MCP `start_simulator`, no `boot_sim` by name).
- Leave an unowned sim booted outside the warm pool (run `sim-pool release <udid>` when your MCP task ends).

## Real iPhone (Device MCP)

A booted sim outside the pool that a host process uses still counts toward the cap and is never shut down.
Use a USB iPhone via Device MCP (`list_devices` -> `build_and_run` / `launch_app` with `device: <iPhone name>` -> `take_screenshot`) for Screen Time shields, FamilyControls prompts, real push delivery, haptics, camera, and NFC. Phones do not count toward the cap.
