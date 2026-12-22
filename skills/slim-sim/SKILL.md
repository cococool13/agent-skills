---
name: slim-sim
description: "Use when creating, checking, or reverting a SimSlim iOS simulator, toggling slimmed features, or running the Xcode MCP build-tap-screenshot loop. For booking/running existing sims, use sim-pool."
---

# Slim simulator

Pool simulator UDIDs live in [../sim-pool/pool.txt](../sim-pool/pool.txt) (declarative spec in [../sim-pool/pool.spec](../sim-pool/pool.spec); book them through `sim-pool`; never boot them directly). Revert any slimmed simulator to stock with `simslim off <udid>`.

- **Default profile (`nano.json`):** all 16 optional daemon categories disabled (~78 procs, ~0.70 GB RAM). Per-job capabilities are toggled live with zero reboot via `sim-pool run --needs store,widgets -- ...` (or `simslim enable <udid> <category>`).
- **Full-feature profile (`profile.json`):** `simslim on <udid> --except store,web,family,widgets,apps,telemetry,other` (~144 procs, ~1.43 GB RAM).

## Commands

- Reconcile/rebuild the entire pool automatically (preferred):
  `"$HOME/.agents/skills/sim-pool/sim-pool" sync`
- Create a single slim sim manually:
  `"$HOME/.agents/skills/slim-sim/slim-sim.sh" create [name] [device-type] [runtime]`
- Check a slim sim (verify + measure; shuts down if it booted it):
  `"$HOME/.agents/skills/slim-sim/slim-sim.sh" check <udid>`
- App needs a dropped category for a one-off session: `simslim enable <udid> store,widgets` (live, no reboot).
- Revert to stock: `simslim off <udid>`.
- Never slim, erase, or delete a sim you didn't create. Real-device only: Screen Time shields/FamilyControls prompt, haptics, camera, NFC, real push delivery.

## Xcode MCP loop

With Xcode open and the agent approved once:
`python3 -I "$HOME/.agents/skills/slim-sim/xcode_loop.py" <proj> "<destination>" <udid> <out_dir> "x y" -- <launch args>`

The loop switches Xcode's active run destination to the slim sim; switch it back in Xcode before running on a phone.
The Xcode MCP tools use the same server (`xcrun mcpbridge`). In Claude Code they are `mcp__xcode__*`, or `mcp__plugin_xcode-integration_xcode__*` when the plugin supplies them. After `DeviceInteractionInstallAndRun`, `xcode_loop.py` polls until `applicationState` is `Running` (failing instead of tapping SpringBoard) and always ends the session. Use hierarchy `hitPoints`.
`activationBundleId` relaunches the app with no arguments: never pass it for apps that must launch seeded.
