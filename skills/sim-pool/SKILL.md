---
name: sim-pool
description: Use before booting, building on, testing on or driving any iOS simulator, so no more than 2 sims run machine-wide. Also covers when to use a real iPhone through Device MCP instead.
---

# Simulator pool

Every agent (Claude, Codex, Cursor) gets an iOS simulator only through `~/.agents/skills/sim-pool/sim-pool`.
The pool is `pool.txt`: two slim sims, `Slim iPhone 17` and `Slim iPhone 17 #2` (profile `../slim-sim/profile.json`).
No more than `SIM_POOL_CAP` (2) sims run at once. Extra callers wait for a slot, then run.

- Shell work (tests, scripts, `just check` pieces): `sim-pool run -- <cmd>`. The command gets `SIM_UDID` and `WAIVE_SIM_ID`.
- MCP work (MobileBuildMCP, Device MCP, Xcode MCP): start `sim-pool hold 60` in the background and read `SIM_UDID=` from its output.
  Point the tool at that UDID (MobileBuildMCP `session_set_defaults` with `simulatorId`; Device MCP `device: <udid>`). Run `sim-pool release <udid>` when you're done.
  A hold ends by itself at the timeout.
- Before every run, sim-pool shuts down leftovers. A leftover is a booted sim that no slot holds and no host process uses.
  After every run, it uninstalls the user apps, resets the keychain and shuts the sim down. Seed again after each run.
- `sim-pool status` shows the slots, the booted sims and free RAM.

Never:
- Create or clone a sim for a task.
- Boot a sim that isn't in the pool (no Device MCP `start_simulator`, no `boot_sim` by name).
- Leave a sim booted after your turn.

A sim outside the pool that a host process is using still counts toward the cap, and sim-pool won't shut it down.
A real iPhone is the only proof for Screen Time shields and the FamilyControls prompt, real push delivery, haptics, camera and NFC.
For those, use Device MCP on a USB iPhone: `list_devices`, then `build_and_run` or `launch_app` with `device: <iPhone name>`, then `take_screenshot`.
Phones don't count toward the cap.
