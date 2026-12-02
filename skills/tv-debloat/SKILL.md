---
name: tv-debloat
description: "Use when Cohen runs /tv-debloat to speed up, debloat, replace the home screen on, or block ads/trackers on a TV or streaming box. Skip for Mac cleanup or phone/tablet optimization."
disable-model-invocation: true
user-invocable: true
argument-hint: "[detect|plan|apply|undo|measure|dns]"
metadata:
  short-description: "Speed up, clean, and de-track any TV safely and reversibly"
---

# TV Debloat & Privacy

Make any TV faster, cleaner, and private with measured before/after metrics, zero destructive actions, and one-command undo. Full CLI flags and examples live in [references/cli-reference.md](references/cli-reference.md).

## Stage-Jump Table

| Argument | Jump to | Primary command |
| --- | --- | --- |
| `detect` | Stage 1 — Discover & detect | `discover`, `detect --out`, `setup-guide`, `connect --wait 90` |
| `plan` | Stages 2–3 — Interview & plan | `inspect --out ./tv-debloat-run` |
| `apply` | Stage 4 — One-shot execute | `run --approve --plan ... --tv-info ... --out ...` |
| `undo` | Stage 5 — Exact restore | `undo <run_dir>/snapshot --target <IP>:5555` |
| `measure` | Stage 7 — Measure & report | `measure`, `report` |
| `dns` | Stage 6 — Network blocking | `dns-config`, `measure-dns` |

## Zero-Friction Rules

- **ADB TVs:** Ask Cohen to touch the remote only to (1) enable Developer Options + USB debugging, (2) accept "Allow USB debugging?", and (3) confirm playback at the end. Auto-discover IPs with `discover`, poll with `connect --wait 90`, accept plain app names (`Netflix`, `YouTube`, `Plex`), and execute the entire approved run in one `tv_debloat.py run` call.
- **Non-ADB TVs** (`tizen`, `webos`, `roku`, `appletv`, `vidaa`, `smartcast`): Print the exact remote checklist from `setup-guide` (and [references/non-adb-guides.md](references/non-adb-guides.md)), state OS limits honestly, and generate DNS + router DNAT files in one `dns-config` command.

## Hard Guardrails (Never Break)

- **No root, no bootloader unlock, no firmware flashing, no factory reset** (preserves Widevine L1).
- **Never run `pm uninstall`.** Use ONLY `pm disable-user --user 0 <pkg>` (and verify `"new state: disabled"` in stdout).
- **Never touch:** Wi-Fi, HDMI-CEC, remote/Bluetooth pairing, display, audio, DRM/Widevine, IME (`*.inputmethod.*`), Play Store/Services (`com.android.vending`, `com.google.android.gms`, `com.google.android.gsf`), `com.android.location.fused`, live TV/HDMI input handlers, or brand traps (`com.tcl.suspension`, `com.tcl.ttvs`, `com.tcl.providers.config`, `com.tcl.initsetup`, `com.amazon.firebat`).
- **Never disable the active HOME launcher** until a replacement is installed, set default, and verified in `mFocusedApp`/`mResumedActivity`/`topResumedActivity`.
- **Never modify a TV without explicit ownership confirmation and explicit plan approval (`--approve`).**
- **Never launch unknown OEM service apps;** static `dumpsys package` inspection handles them safely.

## Workflow

Script: `python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" <subcommand>`

### Stage 1 — Detect & Connect
1. Confirm brand, model, OS, and ownership. Run `discover` (read-only) and `detect --out ./tv-debloat-run` + `setup-guide --format md`.
2. For ADB TVs (`androidtv`, `googletv`, `firetv`), ask about USB devices/USB Ethernet, then run `connect --host <IP> --wait 90`. For non-ADB TVs, jump to Stage 2 + Stage 6.

### Stage 2 — Interview (Strictly ONE Question at a Time)
1. **Apps, services & inputs** to keep vs remove/hide.
2. **Home screen choice** (with [references/launchers.md](references/launchers.md)): *Stock clean*, *FLauncher / Projectivy*, or *CleanYourTV* (ADB + SDK ≥ 26 + sideloading allowed).
3. **Privacy defaults:** Confirm turning OFF ACR, personalized ads, voice/usage telemetry, and sponsored rows.
4. **Network layer (optional):** AdGuard Home / Pi-hole / NextDNS (with per-device logging) or Android 9+ Private DNS.

### Stage 3 — Plan (Wait for Explicit Yes)
Run `inspect --target <IP>:5555 --keep-apps ... --launcher ... --animation ... --out ./tv-debloat-run` (writes `plan.json`, `PLAN.md`, and `tv-info.json`). Present the plain-English list of packages (ranked by live RAM), settings, turbo optimizations, launcher steps, and DNS rules. **Stop and wait for explicit approval.**

### Stage 4 — One-Shot Execute & Verify
After approval, run `run --target <IP>:5555 --plan ./tv-debloat-run/plan.json --tv-info ./tv-debloat-run/tv-info.json --out ./tv-debloat-run --approve [--include-boot] [--verify-undo]`. This snapshots, applies in ≤10-package batches with O(log N) bisection, applies runtime turbo, switches launcher if installed (preserving it across `--verify-undo`), measures cold launch (`am force-stop` + `am start -W`), and writes `REPORT.md`.

### Stage 5 — Undo
Run `<run_dir>/snapshot/undo.sh` (calls `undo <run_dir>/snapshot --target <IP>:5555`). Restores packages, ONLY settings modified by `apply_plan` (never clobbering OS-drifted settings), appops/standby/AOT, and HOME activity; exits `0` only on 100% match.

### Stage 6 — Network Layer (Optional)
Run `dns-config` for blocklists/allowlists + router DNAT (`unifi`, `openwrt`, `pfsense`, `mikrotik`, or `all`) to redirect port 53 and block DoT 853. Measure before/after tracker req/hr with `measure-dns`.

### Stage 7 — Proof Report
Ensure `REPORT.md` covers: before/after metrics table, full plain-English change list, undo parity result, kept-app launch/playback confirmation, and any honest hardware/OS walls.
