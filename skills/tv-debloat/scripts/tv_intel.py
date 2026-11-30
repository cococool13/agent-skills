#!/usr/bin/env python3
"""Intelligence module for tv_debloat:
1. Fast parallel LAN TV discovery (ARP + OUI vendor + service port fingerprinting).
2. Static manifest risk & live RAM impact analyzer (via `dumpsys package` & `dumpsys meminfo`, never launching apps).
3. Zero-leak router DNAT / DoT / DoH firewall rule generators (UniFi, OpenWrt, pfSense/OPNsense, MikroTik).
"""

from __future__ import annotations

import concurrent.futures
import pathlib
import re
import socket
import subprocess
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Common TV / streaming-box MAC OUI prefixes (first 3 octets uppercase)
TV_OUI_VENDORS: Dict[str, Tuple[str, str]] = {
    "00:17:88": ("Philips", "androidtv"),
    "00:1D:BA": ("Sony", "androidtv"),
    "30:52:CB": ("Sony", "androidtv"),
    "AC:9B:0A": ("Sony", "androidtv"),
    "38:1F:8D": ("TCL", "googletv"),
    "4C:17:44": ("TCL", "googletv"),
    "64:1C:B0": ("Samsung", "tizen"),
    "8C:79:F5": ("Samsung", "tizen"),
    "CC:6E:A4": ("Samsung", "tizen"),
    "54:BD:79": ("Samsung", "tizen"),
    "A8:23:FE": ("LG", "webos"),
    "78:5D:C8": ("LG", "webos"),
    "CC:2D:8C": ("LG", "webos"),
    "AC:3A:7A": ("Roku", "roku"),
    "B0:A7:37": ("Roku", "roku"),
    "D8:31:34": ("Roku", "roku"),
    "DC:3A:5E": ("Roku", "roku"),
    "44:65:0D": ("Amazon", "firetv"),
    "74:C2:46": ("Amazon", "firetv"),
    "FC:65:DE": ("Amazon", "firetv"),
    "68:37:E9": ("Amazon", "firetv"),
    "00:04:4B": ("Nvidia Shield", "androidtv"),
    "48:B0:2D": ("Nvidia Shield", "androidtv"),
    "64:CC:2E": ("Xiaomi", "androidtv"),
    "78:11:DC": ("Xiaomi", "androidtv"),
    "F0:B4:29": ("Xiaomi", "androidtv"),
    "54:60:09": ("Google Chromecast", "googletv"),
    "F4:F5:D8": ("Google Chromecast", "googletv"),
    "D0:03:4B": ("Apple TV", "appletv"),
    "70:56:81": ("Apple TV", "appletv"),
    "C8:69:CD": ("Apple TV", "appletv"),
}

# Read-only service port fingerprints (TCP connect check only, no payload sent)
TV_SERVICE_PORTS: Dict[int, Tuple[str, str]] = {
    5555: ("adb", "androidtv"),
    5877: ("adb_alt", "androidtv"),
    8008: ("google_cast", "googletv"),
    8060: ("roku_ecp", "roku"),
    3000: ("webos_ssap", "webos"),
    3001: ("webos_ssap_tls", "webos"),
    8001: ("samsung_tizen_ws", "tizen"),
    8002: ("samsung_tizen_wss", "tizen"),
    7000: ("airplay", "appletv"),
}

# Static manifest signals that automatically LOCK a package as untouchable
MANIFEST_LOCK_PERMISSIONS = (
    "android.permission.BIND_TV_INPUT",
    "android.permission.HDMI_CEC",
    "android.permission.MODIFY_PARENTAL_CONTROLS",
    "android.permission.BIND_INPUT_METHOD",
    "android.permission.ACCESS_DRM_CERTIFICATES",
    "android.permission.BLUETOOTH_PRIVILEGED",
    "android.permission.NETWORK_STACK",
    "android.permission.CONFIGURE_WIFI_DISPLAY",
)

MANIFEST_LOCK_ACTIONS = (
    "android.media.tv.TvInputService",
    "android.view.InputMethod",
    "android.intent.category.HOME",
)

BLOAT_NAME_SIGNALS = (
    "ad",
    "ads",
    "advert",
    "analytic",
    "metric",
    "telemetry",
    "track",
    "acr",
    "samba",
    "alphonso",
    "anoki",
    "promo",
    "recommend",
    "shop",
    "store",
    "demo",
    "push",
    "report",
    "feedback",
    "cleaner",
    "guard",
    "booster",
    "stat",
    "logmanager",
)


def parse_arp_table(arp_output: str) -> List[Dict[str, str]]:
    """Parse macOS/Linux `arp -a` output into [{ip, mac, hostname}]."""
    entries: List[Dict[str, str]] = []
    for line in arp_output.splitlines():
        m = re.search(r"^([^\s]+)\s+\((\d+\.\d+\.\d+\.\d+)\)\s+at\s+([0-9a-fA-F:]+)", line.strip())
        if not m:
            continue
        host, ip, mac_raw = m.group(1), m.group(2), m.group(3)
        if mac_raw.lower() in ("(incomplete)", "ff:ff:ff:ff:ff:ff"):
            continue
        # Normalize single-digit mac octets (macOS prints `0:1d:ba:...`)
        parts = [p.zfill(2).upper() for p in mac_raw.split(":")]
        if len(parts) != 6:
            continue
        entries.append(
            {
                "hostname": "" if host == "?" else host,
                "ip": ip,
                "mac": ":".join(parts),
            }
        )
    return entries


def _probe_port(ip: str, port: int, timeout: float = 0.25) -> bool:
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


def discover_tvs(
    arp_output: Optional[str] = None,
    probe_ports: bool = True,
    timeout: float = 0.25,
    max_workers: int = 24,
) -> List[Dict[str, Any]]:
    """Discover likely TVs/streaming boxes on the local LAN (read-only; never connects ADB)."""
    if arp_output is None:
        proc = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=5)
        arp_output = proc.stdout if proc.returncode == 0 else ""

    hosts = parse_arp_table(arp_output)
    candidates: List[Dict[str, Any]] = []

    def _inspect_host(entry: Dict[str, str]) -> Optional[Dict[str, Any]]:
        ip = entry["ip"]
        mac = entry["mac"]
        oui = mac[:8]
        vendor, guessed_os = TV_OUI_VENDORS.get(oui, ("", ""))

        open_services: Dict[int, str] = {}
        inferred_platforms: List[str] = []
        if guessed_os:
            inferred_platforms.append(guessed_os)

        if probe_ports:
            for port, (svc, plat) in TV_SERVICE_PORTS.items():
                if _probe_port(ip, port, timeout=timeout):
                    open_services[port] = svc
                    if plat not in inferred_platforms:
                        inferred_platforms.append(plat)

        hostname = entry["hostname"]
        host_hint = any(
            kw in hostname.lower()
            for kw in ("tv", "bravia", "tcl", "xiaomi", "mitv", "roku", "fire", "shield", "chromecast", "appletv", "lg", "samsung")
        )
        if not vendor and not open_services and not host_hint:
            return None

        adb_ports = [p for p in (5555, 5877) if p in open_services]
        return {
            "ip": ip,
            "mac": mac,
            "hostname": hostname or None,
            "vendor_guess": vendor or "Unknown",
            "platform_guesses": inferred_platforms or ["unknown"],
            "open_services": open_services,
            "adb_ports_open": adb_ports,
            "adb_ready": bool(adb_ports),
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        for res in pool.map(_inspect_host, hosts):
            if res is not None:
                candidates.append(res)

    candidates.sort(key=lambda c: (not c["adb_ready"], -len(c["open_services"]), c["ip"]))
    return candidates


def parse_meminfo_by_package(meminfo_output: str) -> Dict[str, float]:
    """Extract per-package PSS RAM (MB) from `dumpsys meminfo` process summary."""
    ram_mb: Dict[str, float] = {}
    in_pss_section = False
    for line in meminfo_output.splitlines():
        if "Total PSS by process:" in line:
            in_pss_section = True
            continue
        if in_pss_section:
            if not line.strip() or "Total PSS by OOM" in line or "Total PSS by category" in line:
                if ram_mb:
                    break
                continue
            m = re.search(r"([\d,]+)\s*K:\s*([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+)", line)
            if m:
                kb = float(m.group(1).replace(",", ""))
                pkg = m.group(2)
                ram_mb[pkg] = round(ram_mb.get(pkg, 0.0) + kb / 1024.0, 2)
    return ram_mb


def analyze_package_manifest(
    pkg: str,
    dumpsys_output: str,
    ram_mb: float = 0.0,
) -> Dict[str, Any]:
    """Statically analyze `dumpsys package <pkg>` output (NEVER launches the app).

    Returns:
      - auto_untouchable: bool (True if manifest declares TV input, CEC, IME, HOME, DRM, or core BT/Wi-Fi)
      - lock_reasons: list[str]
      - bloat_score: int (0-100, higher = stronger evidence of background telemetry/ad bloat)
      - bloat_reasons: list[str]
      - has_boot_receiver: bool
      - has_leanback_launcher: bool
      - ram_mb: float
    """
    lock_reasons: List[str] = []
    for perm in MANIFEST_LOCK_PERMISSIONS:
        if perm in dumpsys_output:
            lock_reasons.append(f"Declares critical permission {perm}")
    for act in MANIFEST_LOCK_ACTIONS:
        if act in dumpsys_output:
            lock_reasons.append(f"Declares critical intent/service {act}")

    has_boot = "RECEIVE_BOOT_COMPLETED" in dumpsys_output or "BOOT_COMPLETED" in dumpsys_output
    has_internet = "android.permission.INTERNET" in dumpsys_output
    has_leanback = (
        "android.intent.category.LEANBACK_LAUNCHER" in dumpsys_output
        or "android.intent.category.LAUNCHER" in dumpsys_output
    )

    bloat_score = 0
    bloat_reasons: List[str] = []
    if not lock_reasons:
        pkg_lower = pkg.lower()
        tokens = re.split(r"[._-]+", pkg_lower)
        matched_signals = [s for s in BLOAT_NAME_SIGNALS if s in tokens or (len(s) >= 4 and s in pkg_lower)]
        if matched_signals:
            bloat_score += 40
            bloat_reasons.append(f"Package name signals: {', '.join(sorted(set(matched_signals)))}")
        if has_boot and has_internet and not has_leanback:
            bloat_score += 35
            bloat_reasons.append("Headless background service (auto-starts on boot + internet, no user launcher icon)")
        elif has_boot and not has_leanback:
            bloat_score += 20
            bloat_reasons.append("Auto-starts on boot with no launcher icon")
        if ram_mb >= 20.0 and not has_leanback:
            bloat_score += 20
            bloat_reasons.append(f"Heavy background RAM footprint ({ram_mb:.1f} MB PSS)")
        elif ram_mb >= 5.0 and not has_leanback:
            bloat_score += 10
            bloat_reasons.append(f"Active background RAM ({ram_mb:.1f} MB PSS)")

    return {
        "package": pkg,
        "auto_untouchable": bool(lock_reasons),
        "lock_reasons": lock_reasons,
        "bloat_score": min(100, bloat_score),
        "bloat_reasons": bloat_reasons,
        "has_boot_receiver": has_boot,
        "has_leanback_launcher": has_leanback,
        "ram_mb": ram_mb,
    }


def generate_router_dnat(
    router_type: str,
    tv_ip: str,
    dns_server_ip: str,
    out_dir: pathlib.Path,
) -> List[str]:
    """Generate zero-leak DNS interception rules (Port 53 DNAT + Port 853 DoT block) for common routers."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: List[str] = []

    if router_type in ("openwrt", "all"):
        p = out_dir / "router-openwrt-dnat.sh"
        p.write_text(
            f"""#!/bin/sh
# OpenWrt UCI rules: Force all DNS from TV ({tv_ip}) to {dns_server_ip} and block DoT (853)
# Prevents smart TVs from bypassing Pi-hole/AdGuard via hardcoded 8.8.8.8 / 1.1.1.1

uci add firewall redirect
uci set firewall.@redirect[-1].name='TV-Force-DNS-53'
uci set firewall.@redirect[-1].src='lan'
uci set firewall.@redirect[-1].src_ip='{tv_ip}'
uci set firewall.@redirect[-1].src_dport='53'
uci set firewall.@redirect[-1].dest_ip='{dns_server_ip}'
uci set firewall.@redirect[-1].dest_port='53'
uci set firewall.@redirect[-1].proto='tcp udp'
uci set firewall.@redirect[-1].target='DNAT'

uci add firewall rule
uci set firewall.@rule[-1].name='TV-Block-DoT-853'
uci set firewall.@rule[-1].src='lan'
uci set firewall.@rule[-1].src_ip='{tv_ip}'
uci set firewall.@rule[-1].dest='wan'
uci set firewall.@rule[-1].dest_port='853'
uci set firewall.@rule[-1].proto='tcp udp'
uci set firewall.@rule[-1].target='REJECT'

uci commit firewall
/etc/init.d/firewall restart
""",
            encoding="utf-8",
        )
        written.append(str(p))

    if router_type in ("mikrotik", "all"):
        p = out_dir / "router-mikrotik-dnat.rsc"
        p.write_text(
            f"""# MikroTik RouterOS: Force TV ({tv_ip}) DNS to {dns_server_ip} & block DoT (853)
/ip firewall nat add chain=dstnat src-address={tv_ip} protocol=udp dst-port=53 dst-address=!{dns_server_ip} action=dst-nat to-addresses={dns_server_ip} to-ports=53 comment="TV-Force-DNS-UDP"
/ip firewall nat add chain=dstnat src-address={tv_ip} protocol=tcp dst-port=53 dst-address=!{dns_server_ip} action=dst-nat to-addresses={dns_server_ip} to-ports=53 comment="TV-Force-DNS-TCP"
/ip firewall filter add chain=forward src-address={tv_ip} protocol=tcp dst-port=853 action=reject reject-with=tcp-reset comment="TV-Block-DoT-853"
""",
            encoding="utf-8",
        )
        written.append(str(p))

    if router_type in ("unifi", "pfsense", "all"):
        p = out_dir / "router-unifi-pfsense-guide.md"
        p.write_text(
            f"""# Zero-Leak DNS Interception Rules (UniFi / pfSense / OPNsense)

Many smart TVs (Samsung Tizen, LG webOS, Roku, Google TV) hardcode `8.8.8.8`, `8.8.4.4`, or `1.1.1.1` and bypass DHCP DNS.

## Target
- **TV Static IP:** `{tv_ip}`
- **Local DNS Filter (Pi-hole / AdGuard Home):** `{dns_server_ip}`

## pfSense / OPNsense
1. **Firewall → NAT → Port Forward → Add:**
   - Interface: `LAN` (or `IoT` VLAN)
   - Protocol: `TCP/UDP`
   - Source: Single host `{tv_ip}`
   - Destination: Invert match (`!`) Single host `{dns_server_ip}`, Port `53`
   - Redirect target IP: `{dns_server_ip}`, Redirect target port: `53`
2. **Firewall → Rules → LAN/IoT → Add (Block DoT):**
   - Action: `Reject`, Protocol: `TCP/UDP`, Source: `{tv_ip}`, Destination Port: `853`

## UniFi Network (UXG / UDM / UCG)
1. **Settings → Security → Traffic & Firewall Rules → Create Entry:**
   - Block `TCP/UDP` port `853` from `{tv_ip}` to `Internet`.
   - Block `TCP/UDP` port `53` from `{tv_ip}` to `Any` (placed *below* an Allow rule to `{dns_server_ip}:53`).
2. Or enable **Settings → CyberSecure / Content Filtering** or custom **DNAT** (UniFi OS 4.x+: Settings → Routing → NAT → Destination NAT `53 → {dns_server_ip}:53` for source `{tv_ip}`).
""",
            encoding="utf-8",
        )
        written.append(str(p))

    return written
