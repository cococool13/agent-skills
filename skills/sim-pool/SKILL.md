---
name: sim-pool
description: "Use before booting, building on, testing on, or driving any iOS simulator so at most 2 run machine-wide, or to pick a USB iPhone via Device MCP. Skip for creating/slimming sims (use slim-sim)."
---

# Simulator pool

Every agent gets an iOS simulator only through `~/.agents/skills/sim-pool/sim-pool`.
The pool is `pool.txt` (profile `../slim-sim/profile.json`). At most `SIM_POOL_CAP` (2) sims run machine-wide; extra callers wait for a slot.

## Commands

- **Shell work (tests, scripts, `just check`):** `sim-pool run -- <cmd>`. Sets `SIM_UDID` (callers map any project-specific env vars themselves).
- **MCP work (MobileBuildMCP, Device MCP, Xcode MCP):** start `sim-pool hold 60` in the background, read `SIM_UDID=` from output, pass that UDID to the tool (`simulatorId` / `device: <udid>`), then run `sim-pool release <udid>` when done (waits for wipe + shutdown; holds also auto-expire).
- **Health & status:** `sim-pool doctor` checks `pool.txt` UDIDs against `xcrun simctl list devices` (also runs as a fast preflight in `run`/`hold`). `sim-pool status` shows slots, booted sims, and free RAM. `sim-pool sweep` shuts down unowned idle sims.

Before each run, `sim-pool` shuts down leftovers (booted sims with no slot and no host process). After each run, it uninstalls user apps, resets the keychain, and shuts the sim down—re-seed per run.

## Never

- Create or clone a sim for a task.
- Boot a sim outside `pool.txt` (no Device MCP `start_simulator`, no `boot_sim` by name).
- Leave a sim booted after your turn.

## Real iPhone (Device MCP)

A booted sim outside the pool that a host process uses still counts toward the cap and is never shut down.
Use a USB iPhone via Device MCP (`list_devices` -> `build_and_run` / `launch_app` with `device: <iPhone name>` -> `take_screenshot`) for Screen Time shields, FamilyControls prompts, real push delivery, haptics, camera, and NFC. Phones do not count toward the cap.
