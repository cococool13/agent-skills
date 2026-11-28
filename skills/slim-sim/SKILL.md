---
name: slim-sim
description: Use when creating, checking, or reverting a SimSlim (lighter) iOS simulator, re-enabling a slimmed feature for one app, or running Apple's Xcode MCP build-install-tap-screenshot loop against it.
---

# Slim simulator

Pool sims (book them through the `sim-pool` skill; never boot them directly): **Slim iPhone 17** `F8DE8415-5561-4308-8F4B-40A2A73A2D3B` and **Slim iPhone 17 #2** `A4F87D52-C5CD-4D5A-965A-24961506386B` (iOS 27.0). The stock backup was deleted on 2026-11-22; use `simslim off <udid>` to revert.
Profile: `profile.json` = `simslim on <udid> --except store,web,family,widgets,apps,telemetry,other`
(keeps push, StoreKit/RevenueCat, universal links, Screen Time, widgets/Live Activities, MapKit, ATT/AdServices/DeviceCheck, App Intents, PassKit; drops Siri, Spotlight, iCloud, Mail/Calendar/Contacts, Photos, Messages, Continuity, Health, MDM).
Measured 2026-11-14: stock 291 procs / 3.14 GB → this profile 144 / 1.43 GB → everything off 78 / 0.70 GB.

- Create a new one (only when Cohen grows the pool, then add it to `../sim-pool/pool.txt`): `./slim-sim.sh create [name] [device-type] [runtime]`.
- Check: `./slim-sim.sh check <udid>` (verify + doctor + measure).
- App needs a dropped category (HealthKit, iCloud, Contacts, Photos...): `simslim enable <udid> health` (live, lost on next `on`); add `--save profile.json` to keep it.
- Revert to stock: `simslim off <udid>`.
- Never slim, erase or delete a sim you didn't create. Real-device only: Screen Time shields/FamilyControls prompt, haptics, camera, NFC, real push delivery.

Xcode MCP (Xcode open, agent approved once): `python3 -I xcode_loop.py <proj> "Slim iPhone 17" <udid> <out_dir> "x y" -- <launch args>`.
The loop switches Xcode's active run destination to the slim sim; switch it back in Xcode before running on a phone.
The `xcode` plugin (`mcp__plugin_xcode-integration_xcode__*`) is installed; the script is the same server. After `DeviceInteractionInstallAndRun`, capture until `applicationState` is `Running` before tapping, or the tap lands on SpringBoard. Use hierarchy hitPoints.
`activationBundleId` relaunches the app with no arguments: never pass it for apps that must launch seeded (Waive).
