# TV Debloat CLI Reference

All commands run via:

```bash
TV="python3 $HOME/.agents/skills/tv-debloat/scripts/tv_debloat.py"
```

## Stage 1 — Discover, Detect & Connect

```bash
# Read-only parallel LAN discovery (~2s)
$TV discover

# Capability detection (saves tv-info.json when --out is given)
$TV detect --brand "<Brand>" --model "<Model>" --os "<OS>" [--host <IP>] --out ./tv-debloat-run

# Print brand/OS remote-control steps
$TV setup-guide --brand "<Brand>" --model "<Model>" --os "<OS>" --format md

# Auto-poll ADB connect (handles Android 11+ wireless pairing + macOS Local Network check)
$TV connect --host <IP> --wait 90 [--port <CONNECT_PORT> --pair-port <PAIR_PORT> --pair-code <CODE>]
```

## Stage 3 — Inspect & Plan (Read-Only)

```bash
$TV inspect \
  --target <IP>:5555 \
  --keep-apps "Netflix" "YouTube" "Plex" \
  --launcher <stock_clean|flauncher|projectivy|cleanyourtv> \
  --animation <animation_snappy|animation_instant|animation_fast|unchanged> \
  --out ./tv-debloat-run
```

Writes `plan.json`, `PLAN.md`, and `tv-info.json` (if not already created by `detect --out`).

## Stage 4 — One-Shot Execute & Verify (After Approval)

```bash
$TV run \
  --target <IP>:5555 \
  --plan ./tv-debloat-run/plan.json \
  --tv-info ./tv-debloat-run/tv-info.json \
  --out ./tv-debloat-run \
  --approve \
  [--include-boot] \
  [--verify-undo]
```

Individual step subcommands: `measure`, `snapshot`, `apply`, `launcher check|install|switch`, `verify-reboot`, `report`.

## Stage 5 — Undo (One Command + Verification)

```bash
# Direct or via <run_dir>/snapshot/undo.sh
$TV undo ./tv-debloat-run/snapshot --target <IP>:5555
```

Restores package enable/disable state, ONLY settings modified by `apply_plan` (leaving OS-drifted settings untouched), appops/standby/AOT state, and default HOME activity. Exits `0` only on 100% parity.

## Stage 6 — Network Layer (DNS & Router DNAT)

```bash
$TV dns-config \
  --platform <androidtv|firetv|tizen|webos|roku|appletv|vidaa|smartcast> \
  --provider <adguard|pihole|nextdns|all> \
  [--router <unifi|openwrt|pfsense|mikrotik|all> --tv-ip <TV_IP> --dns-ip <DNS_IP>] \
  --out ./tv-debloat-run/dns

$TV measure-dns --log <querylog> --tv-ip <IP> --window-hours 1 --platform <platform>
```

## Stage 7 — Measure & Proof Report (Standalone)

```bash
$TV measure --target <IP>:5555 --keep-apps com.netflix.ninja --platform <platform> --out ./tv-debloat-run/after.json

$TV report \
  --tv-info ./tv-debloat-run/tv-info.json \
  --before ./tv-debloat-run/before.json \
  --after ./tv-debloat-run/after.json \
  --apply-result ./tv-debloat-run/apply-result.json \
  --undo-result ./tv-debloat-run/undo-verify.json \
  --duration-min <minutes> \
  --out ./tv-debloat-run/REPORT.md
```
