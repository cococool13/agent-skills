---
name: sim-pool
description: "Use before booting, building on, testing on, or driving any iOS simulator so at most 2 run machine-wide, or to pick a USB iPhone via Device MCP. Skip for creating/slimming sims (use slim-sim)."
---

# Simulator pool (v2: nano-first + APFS CoW golden snapshots)

Every agent gets an iOS simulator only through `~/.agents/skills/sim-pool/sim-pool`.
The pool is declaratively defined in `pool.spec` and materialized into `pool.txt` using the `nano` profile (`../slim-sim/nano.json`: all 16 optional daemon categories off, ~0.7 GB RAM). `SIM_POOL_CAP` defaults to `auto` (2 normally, 1 when under 10% of RAM is available).

## Commands

- **Shell work (tests, scripts, `ci check`):** `sim-pool run [--needs store,widgets] [--fresh] -- <cmd>`. Sets `SIM_UDID`.
  - Pass `--needs <categories>` when a run actually needs optional iOS services (`store`, `widgets`, `family`, `web`, `apps`, `health`, `photos`, `icloud`, etc.); `sim-pool` enables them live (~200 ms, no reboot) and disables them back to `nano` on exit. Repos can also commit a `.sim-pool.needs` file (or set `SIM_POOL_NEEDS`) so every `run`/`hold` inside that repo automatically enables those categories.
  - Pass `--fresh` to perform an instant APFS CoW (`cp -c`) reset from the golden snapshot before booting.
  - Set `SIM_POOL_SLIM_WATCH=1` when running `xcodebuild -parallel-testing-enabled YES` so dynamic clones are slimmed on boot.
- **MCP work (MobileBuildMCP, Device MCP, Xcode MCP):** start `sim-pool hold [--needs ...] [--prefer-device]` in the background, read `SIM_UDID=` from output, pass that UDID to the tool (`simulatorId` / `device: <udid>`), then run `sim-pool release <udid>` when done (add `--shutdown` or `--fresh` to skip warm keep).
  - A hold is guaranteed for 15 minutes. After that it lasts up to 60 minutes (or the number you pass) only while nobody is waiting. Still using it? Run `sim-pool renew <udid>` at least every 15 minutes, before each long step. If renew fails, stop using that sim and book again.
  - Release as soon as the simulator work ends; do not hold one while you edit or build.
- **Several apps at once:** waiting jobs queue in order, but an app with no simulator goes ahead of one that already has one (all worktrees of a repo count as one app). `sim-pool status` lists who is waiting; `~/.cache/sim-pool/waits.log` records every wait.
  - `--prefer-device` routes straight to a connected USB iPhone (`DEVICE_KIND=physical`, 0 MB Mac RAM) and falls back to a `nano` simulator if none is connected.
- **Hash-gated delta install:** `sim-pool install <udid> <path/to/App.app>` skips `xcrun simctl install` when the `.app` binary/signature hash is unchanged and still installed.
- **Self-healing, snapshots & maintenance:**
  - `sim-pool sync [--rebuild]` reconciles `pool.txt` against `pool.spec` on the latest standard iOS runtime, slims to `nano`, runs `disk-clean`, and captures APFS CoW golden snapshots.
  - `sim-pool doctor` verifies `pool.txt` and auto-heals via `sync` if an Xcode update invalidated old UDIDs (`--no-heal` for read-only check).
  - `sim-pool snapshot [udid|--all]` refreshes APFS CoW golden snapshots; `sim-pool reset <udid>` resets a sim's data directory in ~30 ms from its golden snapshot.
  - `sim-pool prune-runtimes [--delete]` lists or deletes duplicate/unused iOS runtimes.
  - `sim-pool status` shows live/stale slots, warm idle sims, golden snapshots, watchdog state, and free RAM.
  - `sim-pool sweep [--all]` shuts down unowned leftovers and expired warm sims (`--all` shuts down warm sims too).
  - `sim-pool clean` deletes unavailable devices and runs `simslim disk-clean` on pool simulators.

## Warm pool & Watchdog

- By default (`SIM_POOL_WARM_SECONDS=300`), after a run finishes, `sim-pool` uninstalls user apps, resets the keychain, disables any `--needs` categories back to `nano`, and keeps the simulator warm for 5 minutes (~50 ms reuse).
- When a warm sim expires (or shuts down), `sim-pool` automatically swaps its `data/` back to a pristine APFS CoW clone of its golden snapshot so disk bloat never accumulates.
- The `com.cohen.sim-pool-watchdog` LaunchAgent runs `sim-pool watchdog` continuously: it auto-slims unowned stock simulators (`0/173`) to `nano` without ever touching owned `--needs` jobs, skips reaping whenever `Simulator.app` or Xcode's debugger is active, and reaps headless leftovers after a 60s grace period (or idle warm sims immediately when available RAM < 8%).

## Fast Device MCP / MobileBuildMCP / Xcode MCP loops

- **Accessibility-first, not screenshot-first:** inspect UI via accessibility hierarchy / `describe-ui` / `accessibilityIdentifier` / hierarchy `hitPoints`; capture a screenshot only for final visual verification.
- **Jump straight to the screen:** use deep links (`xcrun simctl openurl "$SIM_UDID" ...`) or launch arguments (`DISABLE_ANIMATIONS=1`) instead of tapping through onboarding every iteration.
- **Build once, run many:** split `build-for-testing` / `test-without-building` or `build` once + `sim-pool install` + `launch_app`.
- **Keep simulators headless:** never open `Simulator.app` GUI during automated runs (`simslim boot` / `xcrun simctl boot` runs headless with full Metal rendering).

## Never

- Create or clone a sim manually for a task.
- Boot a sim outside `pool.txt` (no Device MCP `start_simulator`, no `boot_sim` by name).
- Leave an unowned sim booted outside the warm pool (run `sim-pool release <udid>` when your MCP task ends).

## Real iPhone (Device MCP)

Use a USB iPhone via `sim-pool hold --prefer-device` or Device MCP (`list_devices` -> `build_and_run` / `launch_app` with `device: <iPhone name>`) for Screen Time shields, FamilyControls prompts, real push delivery, haptics, camera, and NFC. Phones use 0 Mac RAM and do not count toward the cap.
