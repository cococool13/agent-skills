---
name: tv-debloat
description: "Use when Cohen asks to speed up, debloat, replace the home screen on, or block ads and trackers on any TV or streaming box."
disable-model-invocation: true
user-invocable: true
argument-hint: "[detect|plan|apply|undo|measure|dns]"
metadata:
  short-description: "Speed up, clean, and de-track any TV safely and reversibly"
---

# TV Debloat & Privacy

Make any TV dramatically faster, cleaner, and private — with a measured before/after report, zero destructive actions, and one-command undo.

Built from `tv.cobanov.dev` (`@IntCyberDigest`), `Gathin23/cleanyourtv` (`@gathint`), `@0900mihir`, and current community lists for Android/Google TV, Fire TV, Samsung Tizen, LG webOS, Roku, and Apple TV.

## Minimum User Work (Zero-Friction Rules)

The user should do the **absolute minimum number of clicks and replies**:
- **On ADB TVs:** The user ONLY touches the TV remote to (1) enable Developer Options + USB debugging once, (2) press OK on the single "Allow USB debugging?" prompt, and (3) confirm audio/playback at the end. Everything else is automated:
  - Auto-discover the TV's IP with `discover` (never make the user hunt through Network Status unless `discover` finds nothing).
  - Auto-poll with `connect --host <IP> --wait 90` while the user toggles debugging on the TV — no "okay try again now" back-and-forth.
  - Accept plain app names (`Netflix`, `YouTube`, `Plex`, `Disney+`, `Apple TV`) — `inspect` resolves them to exact package IDs automatically. Never ask the user for a package name.
  - After the user says **yes** to the plan, execute the entire workflow (before-measure → snapshot + `undo.sh` → batched apply + bisection → runtime turbo → launcher switch → optional reboot & drift check → after-measure → proof `REPORT.md`) in **one single `tv_debloat.py run` call**.
- **On non-ADB TVs:** Print the exact 3–5 remote clicks from `setup-guide` in one clean checklist, and auto-generate all DNS blocklist + router DNAT files in one command.

## Hard Guardrails (Never Break)

- **No root, no bootloader unlock, no firmware flashing, no factory reset.** (They wipe the TV and can drop Widevine L1 → L3, breaking HD/4K streaming.)
- **Never run `pm uninstall`.** Use ONLY `pm disable-user --user 0 <pkg>`, which is 100% reversible with `pm enable <pkg>`.
- **Never touch:** Wi-Fi, HDMI-CEC, remote/Bluetooth pairing, display, audio, DRM/Widevine, keyboard/IME (`*.inputmethod.*`), Play Store/Services (`com.android.vending`, `com.google.android.gms`, `com.google.android.gsf`), `com.android.location.fused` (bootloop), live TV/HDMI input handlers, or brand traps (`com.tcl.suspension`, `com.tcl.ttvs`, `com.tcl.providers.config`, `com.tcl.initsetup`, `com.amazon.firebat`).
- **Never disable the active HOME launcher** until a replacement launcher is installed, set as default, and verified focused (`dumpsys activity activities | grep mFocusedApp`).
- **Never touch a TV without explicit ownership confirmation and explicit plan approval.**
- **Zero telemetry / zero secrets:** Nothing leaves the Mac except what the TV already sends. Never store API keys or passwords in files or chat.
- **Be honest about OS/hardware walls:** If a TV cannot be debloated (Tizen, webOS, Roku, Apple TV, VIDAA, SmartCast, or locked China-market/SDK<26 sets), say so clearly, apply only what settings + DNS allow, and never fake a win.

## Script Location

All commands run via the installed CLI (`tv-debloat` on `PATH` or the canonical skill script):

```bash
python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" <subcommand>
```

---

## Stage 1 — Detect & Auto-Discover

1. Ask for the TV or streaming box **brand, model, and OS** (and confirm it is Cohen's TV). Optionally run read-only parallel LAN discovery to find the TV's IP automatically (~2s; never connects without confirmation):
   ```bash
   python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" discover
   ```
2. Run capability detection — this automatically includes **brand- and OS-specific remote-control instructions** (`setup_instructions`) for enabling TV debugging or privacy settings:
   ```bash
   python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" detect --brand "<Brand>" --model "<Model>" --os "<OS>" [--host <IP>]
   python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" setup-guide --brand "<Brand>" --model "<Model>" --os "<OS>" --format md
   ```
3. **If Settings + Network-only** (`tizen`, `webos`, `roku`, `appletv`, `vidaa`, `smartcast`):
   - State the exact OS limit and walk Cohen through the brand-specific remote steps printed by `setup-guide` (and `references/non-adb-guides.md`).
   - Proceed through Stages 2, 3, and 6 (privacy settings + DNS blocklist + router DNAT + DNS log measurement).
4. **If ADB-capable** (`androidtv`, `googletv`, `firetv`):
   - Show the exact remote steps from `setup-guide` (covers Google TV, Android TV, Fire TV, Sony Bravia, TCL, Xiaomi, Nvidia Shield, Hisense, Chromecast, Onn, plus the USB port power warning).
   - **USB port warning:** Ask what is plugged into the TV's USB ports, and separately whether Ethernet uses a USB adapter.
   - Connect using `connect --wait 90` (polls automatically while Cohen enables debugging and clicks OK on the TV, handles Android 11+ Wireless pairing `--pair-port`/`--pair-code` + `tcpip 5555`, and auto-diagnoses macOS Local Network privacy blocking stock `adb`):
     ```bash
     python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" connect --host <IP> --wait 90 [--pair-port <PAIR_PORT> --pair-code <CODE>]
     ```
   - Tell Cohen when the on-screen "Allow USB debugging?" prompt appears.

---

## Stage 2 — Interview (Strictly ONE Question at a Time)

Ask these **one at a time**, waiting for Cohen's answer before asking the next:

1. **Apps, services & inputs:** Which apps, services, and inputs do you actually use (e.g., Netflix, YouTube, Plex, HDMI game consoles, antenna/Live TV, voice assistant, Chromecast, system updates), and what should be removed or hidden?
2. **Home screen choice:** Present real options for this OS with visual previews from `references/launchers.md`:
   - *Stock but clean* (disable ad feeds, keep stock launcher)
   - *Lightweight launcher* (FLauncher or Projectivy Launcher)
   - *Apple TV-style custom launcher* (CleanYourTV — only if ADB + Android 8.0+ / SDK ≥ 26 + sideloading allowed)
   - *(On non-ADB TVs: native privacy cleanup or "Dumb Monitor" + external streamer)*
3. **Tracking, telemetry & ads:** Confirm the privacy defaults (all turned **OFF** by default in the plan): ACR / viewing data, personalized ads, voice & usage telemetry, and sponsored home-screen rows. Ask if anything should stay on.
4. **Network layer (optional):** Ask whether Cohen wants DNS-level ad/tracker blocking via **AdGuard Home**, **Pi-hole**, or **NextDNS** (with per-device logging to measure tracker requests/hr), or Android 9+ Private DNS (only if the router does not already run Pi-hole/AdGuard Home).

---

## Stage 3 — Plan (Wait for Explicit Yes)

1. For ADB-capable TVs, inspect packages in parallel (automatically runs static manifest risk scoring on unknown packages, auto-locks any unknown TV-input/CEC/IME/HOME/DRM package, ranks candidates by live PSS RAM, and prepares reversible runtime turbo optimizations — `appops` background throttle, `standby-bucket=restricted`, ART AOT pre-compilation, Android 11+ `cached_apps_freezer`, and RAM-aware `max_cached_processes`):
   ```bash
   python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" inspect \
     --target <IP>:5555 \
     --keep-apps <pkg1> <pkg2> ... \
     --launcher <stock_clean|flauncher|projectivy|cleanyourtv> \
     --animation <animation_snappy|animation_instant|animation_fast> \
     --out ./tv-debloat-run
   ```
   Never launch unknown OEM factory/service apps; static `dumpsys package` inspection handles them safely.
2. Print a **plain-English list** of every planned change:
   - Packages to disable (ranked by live RAM impact, with what each does and estimated MB reclaimed).
   - Settings, animation scales (`0.25x` snappy / `0.0x` instant / `0.5x` fast), and reversible runtime turbo optimizations (kept-app background throttle, ART AOT pre-compilation, cgroup freezer).
   - Launcher steps (if chosen).
   - DNS blocklist + optional zero-leak router DNAT rules (if chosen).
3. **Stop and wait for explicit approval ("yes") before modifying anything.**

---

## Stage 4 — One-Shot Execute & Verify (After Approval)

Run the entire approved pipeline in **one command** (captures before-metrics, saves full snapshot + `undo.sh`, applies in ≤10-package batches with automatic O(log N) bisection, applies runtime turbo, switches launcher if installed, optionally reboots + runs `verify-reboot` + verifies undo parity, captures after-metrics, and writes `REPORT.md`):

```bash
python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" run \
  --target <IP>:5555 \
  --plan ./tv-debloat-run/plan.json \
  --tv-info ./tv-debloat-run/tv-info.json \
  --out ./tv-debloat-run \
  --approve \
  [--include-boot] \
  [--verify-undo]
```

*(Individual subcommands `measure`, `apply`, `launcher check|install|switch`, `verify-reboot`, and `report` remain available if you want step-by-step control.)*

---

## Stage 5 — Undo (One Command + Verification)

Every apply run writes `<run_dir>/snapshot/undo.sh`, which executes:

```bash
python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" undo <run_dir>/snapshot --target <IP>:5555
```

This restores every package enable/disable state, every modified `global`/`secure`/`system` setting (including deleting newly added keys), animation scales, private DNS, and default HOME activity, and exits `0` only when current TV state matches `snapshot.json` 100%.

---

## Stage 6 — Network Layer (Optional, If Chosen)

1. Generate platform-tailored blocklists, allowlists, and optional zero-leak router DNAT rules (`unifi`, `openwrt`, `pfsense`, `mikrotik`, or `all`):
   ```bash
   python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" dns-config \
     --platform <platform> \
     --provider <adguard|pihole|nextdns|all> \
     [--router <unifi|openwrt|pfsense|mikrotik|all> --tv-ip <TV_IP> --dns-ip <DNS_IP>] \
     --out ./tv-debloat-run/dns
   ```
2. Remind Cohen to add a router DNAT rule for TCP/UDP port 53 (and block DoT 853) from the TV's static IP if the TV hardcodes `8.8.8.8`/`1.1.1.1`.
3. Measure before/after tracker traffic from the per-device DNS log or `tcpdump -n host <TV_IP> and port 53`:
   ```bash
   python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" measure-dns --log <querylog> --tv-ip <IP> --window-hours 1 --platform <platform>
   ```

---

## Stage 7 — Proof Report

Generate the final before/after proof report:

```bash
python3 "$HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py" report \
  --tv-info ./tv-debloat-run/tv-info.json \
  --before ./tv-debloat-run/before.json \
  --after ./tv-debloat-run/after.json \
  --apply-result ./tv-debloat-run/apply-result.json \
  --undo-result ./tv-debloat-run/undo-verify.json \
  --duration-min <minutes> \
  --out ./tv-debloat-run/REPORT.md
```

Include:
1. Before/after metrics table (cold boot, home-to-app launch, UI frame time & animation scale, idle RAM & background processes, tracker requests/hr, sponsored rows, run duration ≤15 min).
2. Full change list with plain-English descriptions.
3. Undo test result (apply → undo → 100% snapshot match).
4. Kept-app launch and playback confirmation.
5. Any hardware or OS wall reached, named honestly with the best real number achieved.
