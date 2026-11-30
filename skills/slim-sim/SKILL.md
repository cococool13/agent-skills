---
name: slim-sim
description: "Use when creating, checking, or reverting a SimSlim iOS simulator, toggling slimmed features, or running the Xcode MCP build-tap-screenshot loop. For booking/running existing sims, use sim-pool."
---

# Slim simulator

Pool simulator UDIDs live in [../sim-pool/pool.txt](../sim-pool/pool.txt) (book them through `sim-pool`; never boot them directly). Revert any slimmed simulator to stock with `simslim off <udid>`.

Profile: `profile.json` = `simslim on <udid> --except store,web,family,widgets,apps,telemetry,other`
(keeps push, StoreKit/RevenueCat, universal links, Screen Time, widgets/Live Activities, MapKit, ATT/AdServices/DeviceCheck, App Intents, PassKit; drops Siri, Spotlight, iCloud, Mail/Calendar/Contacts, Photos, Messages, Continuity, Health, MDM).
Measured 2026-11-14: stock 291 procs / 3.14 GB → this profile 144 / 1.43 GB → everything off 78 / 0.70 GB.

## Commands

- Create a new slim sim (only when Cohen grows or rebuilds the pool, then update `../sim-pool/pool.txt` and run `sim-pool doctor`):
  `"$HOME/.agents/skills/slim-sim/slim-sim.sh" create [name] [device-type] [runtime]`
- Check a slim sim (verify + doctor + measure; shuts down if it booted it):
  `"$HOME/.agents/skills/slim-sim/slim-sim.sh" check <udid>`
- App needs a dropped category (HealthKit, iCloud, Contacts, Photos...): `simslim enable <udid> health` (live, lost on next `on`); add `--save "$HOME/.agents/skills/slim-sim/profile.json"` to keep it.
- Revert to stock: `simslim off <udid>`.
- Never slim, erase, or delete a sim you didn't create. Real-device only: Screen Time shields/FamilyControls prompt, haptics, camera, NFC, real push delivery.

## Xcode MCP loop

With Xcode open and the agent approved once:
`python3 -I "$HOME/.agents/skills/slim-sim/xcode_loop.py" <proj> "<destination>" <udid> <out_dir> "x y" -- <launch args>`

The loop switches Xcode's active run destination to the slim sim; switch it back in Xcode before running on a phone.
The `xcode` plugin (`mcp__plugin_xcode-integration_xcode__*`) uses the same server (`xcrun mcpbridge`). After `DeviceInteractionInstallAndRun`, `xcode_loop.py` polls until `applicationState` is `Running` (failing instead of tapping SpringBoard) and always ends the session. Use hierarchy `hitPoints`.
`activationBundleId` relaunches the app with no arguments: never pass it for apps that must launch seeded.
