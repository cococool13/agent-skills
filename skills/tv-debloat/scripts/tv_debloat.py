#!/usr/bin/env python3
"""TV Debloat & Privacy Toolkit — safe, reversible, measured TV optimization.

Supports:
  - ADB-capable TVs/boxes: Android TV, Google TV, Amazon Fire TV (no root,
    pm disable-user --user 0 only, batch verification, automatic rollback,
    exact one-command undo).
  - Settings + Network-only TVs: Samsung Tizen, LG webOS, Roku, Apple TV,
    Hisense VIDAA, Vizio SmartCast (honest OS limits, DNS blocklists,
    per-device DNS measurement).

Zero third-party dependencies (Python 3.9+ stdlib only). Collects no analytics.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import datetime as dt
import json
import os
import pathlib
import re
import shlex
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
import tv_intel  # noqa: E402
SKILL_ROOT = SCRIPT_DIR.parent
REFS_DIR = SKILL_ROOT / "references"

VALID_PKG_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
FORBIDDEN_ADB_SUBSTRINGS = (
    "pm uninstall",
    "reboot recovery",
    "reboot bootloader",
    "fastboot",
    "wipe",
    "factory_reset",
    "master_clear",
    "su ",
    "su\t",
)

ADB_PLATFORMS = {"androidtv", "googletv", "firetv"}
SETTINGS_ONLY_PLATFORMS = {"tizen", "webos", "roku", "appletv", "vidaa", "smartcast"}

OS_ALIASES = {
    "android": "androidtv",
    "android tv": "androidtv",
    "androidtv": "androidtv",
    "google": "googletv",
    "google tv": "googletv",
    "googletv": "googletv",
    "chromecast": "googletv",
    "shield": "androidtv",
    "nvidia shield": "androidtv",
    "onn": "googletv",
    "xiaomi": "androidtv",
    "fire": "firetv",
    "fire tv": "firetv",
    "firetv": "firetv",
    "fire os": "firetv",
    "fireos": "firetv",
    "amazon": "firetv",
    "samsung": "tizen",
    "tizen": "tizen",
    "lg": "webos",
    "webos": "webos",
    "roku": "roku",
    "roku os": "roku",
    "apple": "appletv",
    "apple tv": "appletv",
    "appletv": "appletv",
    "tvos": "appletv",
    "vidaa": "vidaa",
    "smartcast": "smartcast",
    "vizio": "smartcast",
}

HONEST_OS_LIMITS = {
    "tizen": (
        "Samsung Tizen does not expose ADB or allow third-party home-screen launchers. "
        "Only TV privacy settings (disabling Viewing Information Services / ACR and Interest-Based Ads) "
        "and network-level DNS blocking (plus router port 53/853 DNAT) can be applied. "
        "For a zero-ad launcher, disconnect the TV from Wi-Fi and use an Apple TV or debloated Android TV box."
    ),
    "webos": (
        "LG webOS does not support ADB debloating without rooting/homebrew (which violates no-root rules). "
        "Only TV privacy settings (disabling Live Plus ACR, Home Promotions, and Content Recommendations) "
        "and network-level DNS blocking can be applied."
    ),
    "roku": (
        "Roku OS is a closed platform with no ADB or custom launcher support. "
        "Only Roku privacy settings (disabling Smart TV Experience ACR and personalized ads) "
        "and network-level DNS blocking can be applied; home-screen ad placeholders may remain as blank frames."
    ),
    "appletv": (
        "Apple tvOS does not support ADB or custom launchers, and already has zero ACR and zero sponsored home-screen rows. "
        "Optimization is limited to disabling tvOS analytics/personalized ads and optional DNS filtering."
    ),
    "vidaa": (
        "Hisense VIDAA OS does not expose Android ADB or custom launchers. "
        "Only privacy settings and network-level DNS blocking apply."
    ),
    "smartcast": (
        "Vizio SmartCast does not expose Android ADB or custom launchers. "
        "Only Viewing Data (ACR) opt-out in settings and network-level DNS blocking apply."
    ),
}


FRIENDLY_APP_ALIASES: Dict[str, List[str]] = {
    "netflix": ["com.netflix.ninja"],
    "youtube": ["com.google.android.youtube.tv"],
    "youtube tv": ["com.google.android.youtube.tvunplugged"],
    "youtube music": ["com.google.android.youtube.tvmusic", "com.google.android.youtube.tv.music"],
    "prime": ["com.amazon.amazonvideo.livingroom", "com.amazon.avod"],
    "prime video": ["com.amazon.amazonvideo.livingroom", "com.amazon.avod"],
    "amazon prime": ["com.amazon.amazonvideo.livingroom", "com.amazon.avod"],
    "disney": ["com.disney.disneyplus"],
    "disney+": ["com.disney.disneyplus"],
    "disney plus": ["com.disney.disneyplus"],
    "apple tv": ["com.apple.atve.androidtv.appletv", "com.apple.atve.amazon.appletv"],
    "appletv": ["com.apple.atve.androidtv.appletv", "com.apple.atve.amazon.appletv"],
    "max": ["com.wbd.stream", "com.hbo.hbonow"],
    "hbo": ["com.wbd.stream", "com.hbo.hbonow"],
    "hbo max": ["com.wbd.stream", "com.hbo.hbonow"],
    "hulu": ["com.hulu.livingroomplus"],
    "plex": ["com.plexapp.android"],
    "jellyfin": ["org.jellyfin.androidtv"],
    "spotify": ["com.spotify.tv.android"],
    "twitch": ["tv.twitch.android.app"],
    "peacock": ["com.peacocktv.peacockandroid"],
    "paramount": ["com.cbs.ott"],
    "paramount+": ["com.cbs.ott"],
    "kodi": ["org.xbmc.kodi"],
    "stremio": ["com.stremio.one"],
    "chromecast": ["com.google.android.apps.mediashell"],
    "cast": ["com.google.android.apps.mediashell"],
    "google assistant": ["com.google.android.katniss"],
    "voice": ["com.google.android.katniss"],
}


def resolve_keep_apps(
    raw_names: Sequence[str],
    installed_packages: Optional[Sequence[str]] = None,
) -> List[str]:
    """Resolve friendly app names (e.g. 'Netflix', 'Disney+', 'Apple TV') or package IDs to exact package names."""
    installed_set = set(installed_packages or [])
    resolved: List[str] = []
    for raw in raw_names:
        token = raw.strip()
        if not token:
            continue
        if validate_package_name(token):
            resolved.append(token)
            continue
        key = token.lower()
        candidates = FRIENDLY_APP_ALIASES.get(key, [])
        if candidates:
            matched = [c for c in candidates if not installed_set or c in installed_set]
            resolved.extend(matched or [candidates[0]])
            continue
        # Fuzzy substring match against installed packages (e.g. "crunchyroll" -> "com.crunchyroll.crunchyroid")
        if installed_set:
            fuzzy = [p for p in sorted(installed_set) if key.replace(" ", "") in p.lower()]
            if fuzzy:
                resolved.extend(fuzzy)
    # Deduplicate preserving order
    seen: Set[str] = set()
    out: List[str] = []
    for p in resolved:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def load_json_ref(filename: str) -> Dict[str, Any]:
    path = REFS_DIR / filename
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_platform(os_name: str, brand: str = "") -> str:
    for raw in (os_name, brand):
        key = raw.strip().lower()
        if key in OS_ALIASES:
            return OS_ALIASES[key]
        for alias, canonical in OS_ALIASES.items():
            if alias and alias in key:
                return canonical
    return "unknown"


def validate_package_name(pkg: str) -> bool:
    return bool(VALID_PKG_RE.match(pkg.strip()))


def is_untouchable(
    pkg: str,
    db: Dict[str, Any],
    active_home: Optional[str] = None,
    replacement_home_verified: bool = False,
) -> Tuple[bool, str]:
    """Return (True, reason) if a package must NEVER be disabled."""
    pkg = pkg.strip()
    if not validate_package_name(pkg):
        return True, f"Invalid package name syntax: {pkg!r}"
    untouchable_map = db.get("untouchable_packages", {})
    if pkg in untouchable_map:
        return True, untouchable_map[pkg]
    for pat in db.get("untouchable_patterns", []):
        if re.search(pat, pkg, re.I):
            return True, f"Matches untouchable system/hardware pattern /{pat}/"
    if active_home and pkg == active_home and not replacement_home_verified:
        return (
            True,
            "Current active HOME launcher — refuse to disable until a replacement launcher is installed and verified focused",
        )
    return False, ""


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str


class AdbTransport:
    """Thin wrapper around the `adb` CLI with safety checks against destructive commands."""

    def __init__(self, target: str, adb_bin: str = "adb", timeout: int = 30):
        self.target = target
        self.adb_bin = adb_bin
        self.timeout = timeout

    def _assert_safe(self, cmd_str: str) -> None:
        lower = cmd_str.lower()
        for bad in FORBIDDEN_ADB_SUBSTRINGS:
            if bad in lower:
                raise RuntimeError(f"Refused forbidden ADB command containing {bad!r}: {cmd_str}")

    def connect(self) -> CommandResult:
        return self._run([self.adb_bin, "connect", self.target])

    def pair(self, pair_target: str, code: str) -> CommandResult:
        return self._run([self.adb_bin, "pair", pair_target, code])

    def tcpip(self, port: int = 5555) -> CommandResult:
        return self._run([self.adb_bin, "-s", self.target, "tcpip", str(port)])

    def push(self, local_path: pathlib.Path, remote_path: str) -> CommandResult:
        return self._run([self.adb_bin, "-s", self.target, "push", str(local_path), remote_path], timeout=120)

    def shell(self, cmd: str, timeout: Optional[int] = None) -> CommandResult:
        self._assert_safe(cmd)
        return self._run([self.adb_bin, "-s", self.target, "shell", cmd], timeout=timeout)

    def reboot(self) -> CommandResult:
        return self._run([self.adb_bin, "-s", self.target, "reboot"])

    def screencap(self, out_path: pathlib.Path) -> CommandResult:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            [self.adb_bin, "-s", self.target, "exec-out", "screencap", "-p"],
            capture_output=True,
            timeout=self.timeout,
        )
        if proc.returncode == 0 and proc.stdout:
            out_path.write_bytes(proc.stdout)
        return CommandResult(proc.returncode, "", proc.stderr.decode("utf-8", errors="replace"))

    def _run(self, args: List[str], timeout: Optional[int] = None) -> CommandResult:
        try:
            proc = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=timeout or self.timeout,
            )
            return CommandResult(proc.returncode, proc.stdout, proc.stderr)
        except FileNotFoundError as exc:
            return CommandResult(127, "", f"adb binary not found: {exc}")
        except subprocess.TimeoutExpired as exc:
            return CommandResult(124, "", f"adb command timed out: {exc}")


# ---------------------------------------------------------------------------
# Parsing helpers (tested directly on real dumpsys/pm/settings outputs)
# ---------------------------------------------------------------------------


def parse_pm_list_packages(output: str) -> List[str]:
    pkgs: List[str] = []
    for line in output.splitlines():
        line = line.strip()
        if not line.startswith("package:"):
            continue
        rest = line[len("package:") :]
        if "=" in rest:
            pkg = rest.rsplit("=", 1)[-1].strip()
        else:
            pkg = rest.strip()
        if pkg:
            pkgs.append(pkg)
    return sorted(set(pkgs))


def parse_settings_list(output: str) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for line in output.splitlines():
        line = line.strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        result[k.strip()] = v.strip()
    return result


def parse_meminfo(output: str) -> Dict[str, Optional[float]]:
    """Parse Total / Used / Free RAM (MB) from `dumpsys meminfo`."""
    def _extract_mb(pattern: str) -> Optional[float]:
        m = re.search(pattern, output, re.I)
        if not m:
            return None
        raw = m.group(1).replace(",", "")
        unit = (m.group(2) or "K").upper()
        val = float(raw)
        if unit.startswith("K"):
            return round(val / 1024.0, 1)
        if unit.startswith("M"):
            return round(val, 1)
        if unit.startswith("G"):
            return round(val * 1024.0, 1)
        return round(val / (1024.0 * 1024.0), 1)

    return {
        "ram_total_mb": _extract_mb(r"Total RAM:\s*([\d,]+)\s*([KMG])"),
        "ram_free_mb": _extract_mb(r"Free RAM:\s*([\d,]+)\s*([KMG])"),
        "ram_used_mb": _extract_mb(r"Used RAM:\s*([\d,]+)\s*([KMG])"),
    }


def parse_am_start_time_ms(output: str) -> Optional[int]:
    """Parse TotalTime or WaitTime (ms) from `am start -W`."""
    for key in ("TotalTime", "WaitTime"):
        m = re.search(rf"^{key}:\s*(\d+)", output, re.M)
        if m:
            return int(m.group(1))
    return None


def parse_gfxinfo(output: str) -> Dict[str, Optional[float]]:
    """Parse janky frame percentage and p95 frame time (ms) from `dumpsys gfxinfo`."""
    jank_pct: Optional[float] = None
    p95_ms: Optional[float] = None
    m_jank = re.search(r"Janky frames:\s*\d+\s*\(([\d.]+)%\)", output)
    if m_jank:
        jank_pct = float(m_jank.group(1))
    m_p95 = re.search(r"95th percentile:\s*([\d.]+)ms", output)
    if m_p95:
        p95_ms = float(m_p95.group(1))
    return {"janky_frames_pct": jank_pct, "ui_frame_p95_ms": p95_ms}


def parse_home_activity(output: str) -> Optional[str]:
    """Extract package name from `cmd package resolve-activity --brief` or `dumpsys activity`."""
    for line in output.splitlines():
        line = line.strip()
        m = re.search(r"([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+)/[^\s\}]+", line)
        if m:
            return m.group(1)
    return None


def parse_ps_process_count(output: str) -> int:
    lines = [l for l in output.splitlines() if l.strip()]
    if lines and ("PID" in lines[0] or "USER" in lines[0]):
        return max(0, len(lines) - 1)
    return len(lines)


# ---------------------------------------------------------------------------
# Core operations
# ---------------------------------------------------------------------------


def get_setup_guide(brand: str, model: str, os_name: str) -> Dict[str, Any]:
    """Return exact brand- and OS-specific remote instructions to allow TV debugging or privacy modifications."""
    guides = load_json_ref("setup-guides.json")
    platform = normalize_platform(os_name, brand)
    brand_lower = f"{brand} {model}".lower()

    if platform in ADB_PLATFORMS:
        adb_guides = guides["adb_guides"]
        base_key = platform if platform in adb_guides else "default_androidtv"
        base = dict(adb_guides[base_key])
        brand_notes: List[str] = []
        matched_brand: Optional[str] = None
        for bkey, bval in guides.get("brand_overrides", {}).items():
            if bkey in brand_lower:
                matched_brand = bval["brand_label"]
                brand_notes.extend(bval.get("notes", []))
        return {
            "brand": brand,
            "model": model,
            "platform": platform,
            "adb_supported": True,
            "title": base["title"],
            "matched_brand_profile": matched_brand,
            "steps": base["steps"],
            "brand_specific_notes": brand_notes,
            "wireless_pairing_steps": base.get("wireless_pairing_steps", []),
            "usb_warning": base.get("usb_warning", ""),
            "turn_off_after": base.get("turn_off_after", ""),
        }

    non_adb = guides["non_adb_guides"].get(platform)
    if non_adb:
        return {
            "brand": brand,
            "model": model,
            "platform": platform,
            "adb_supported": False,
            "title": non_adb["title"],
            "steps": non_adb["steps"],
            "honest_limits": HONEST_OS_LIMITS.get(platform, ""),
        }

    return {
        "brand": brand,
        "model": model,
        "platform": platform,
        "adb_supported": False,
        "title": f"{brand} {model} — Manual Privacy & DNS Setup",
        "steps": [
            "Open TV Settings → Privacy / Terms & Conditions → disable Viewing Information (ACR) and Personalized Ads.",
            "Set manual DNS to your AdGuard Home / Pi-hole / NextDNS server or apply router port 53 DNAT.",
        ],
        "honest_limits": "Unknown TV OS — verify whether it runs Android TV/Google TV/Fire OS before attempting ADB.",
    }


def format_setup_guide_markdown(guide: Dict[str, Any]) -> str:
    lines = [f"# {guide['title']}", ""]
    if guide.get("matched_brand_profile"):
        lines.append(f"**Brand Profile:** {guide['matched_brand_profile']}")
        lines.append("")
    lines.append("## Step-by-Step on the TV Remote")
    for idx, step in enumerate(guide.get("steps", []), 1):
        lines.append(f"{idx}. {step}")
    if guide.get("brand_specific_notes"):
        lines.extend(["", "## Brand-Specific Notes"])
        for note in guide["brand_specific_notes"]:
            lines.append(f"- {note}")
    if guide.get("wireless_pairing_steps"):
        lines.extend(["", "## Android 11+ / Google TV Wireless Pairing (if port 5555 is closed)"])
        for step in guide["wireless_pairing_steps"]:
            lines.append(f"- {step}")
    if guide.get("usb_warning"):
        lines.extend(["", f"> **USB Port Warning:** {guide['usb_warning']}"])
    if guide.get("turn_off_after"):
        lines.extend(["", f"**After finishing:** {guide['turn_off_after']}"])
    if guide.get("honest_limits"):
        lines.extend(["", f"> **OS Limit:** {guide['honest_limits']}"])
    lines.append("")
    return "\n".join(lines)


def connect_tv(
    host: str,
    port: int = 5555,
    pair_port: Optional[int] = None,
    pair_code: Optional[str] = None,
    wait_seconds: int = 0,
    poll_interval: float = 2.0,
    transport: Optional[AdbTransport] = None,
) -> Dict[str, Any]:
    """Connect to an Android/Google/Fire TV over ADB, with auto-wait polling, Wireless pairing & macOS Local Network diagnosis."""
    target = f"{host}:{port}"
    adb = transport or AdbTransport(target)
    steps_log: List[Dict[str, Any]] = []

    if pair_port and pair_code:
        pr = adb.pair(f"{host}:{pair_port}", pair_code)
        steps_log.append({"step": "pair", "rc": pr.returncode, "out": (pr.stdout or pr.stderr).strip()})
        if pr.returncode != 0 and "successfully paired" not in pr.stdout.lower():
            return {"connected": False, "target": target, "steps": steps_log, "error": (pr.stderr or pr.stdout).strip()}

    deadline = time.monotonic() + max(0, wait_seconds)
    cr = CommandResult(1, "", "")
    connected = False
    attempts = 0
    while True:
        attempts += 1
        cr = adb.connect()
        connected = cr.returncode == 0 and ("connected" in cr.stdout.lower() or "already connected" in cr.stdout.lower())
        if connected:
            # Also verify authorization (not stuck in "unauthorized" waiting for TV OK click)
            auth_check = adb.shell("echo ok")
            if auth_check.returncode == 0 and "ok" in auth_check.stdout:
                break
            connected = False
        if time.monotonic() >= deadline:
            break
        time.sleep(poll_interval)

    steps_log.append({"step": "connect", "attempts": attempts, "rc": cr.returncode, "out": (cr.stdout or cr.stderr).strip()})

    if connected and pair_port and port != 5555:
        tr = adb.tcpip(5555)
        steps_log.append({"step": "tcpip_5555", "rc": tr.returncode, "out": (tr.stdout or tr.stderr).strip()})

    result: Dict[str, Any] = {
        "connected": connected,
        "target": target,
        "attempts": attempts,
        "steps": steps_log,
    }
    if not connected:
        err = (cr.stderr or cr.stdout).strip()
        result["error"] = err
        # Diagnose macOS Local Network privacy blocking stock adb binary
        if "no route to host" in err.lower() or "connection refused" in err.lower():
            py_reachable = tv_intel._probe_port(host, port, timeout=0.5)
            result["python_tcp_reachable"] = py_reachable
            if py_reachable:
                result["macos_local_network_block"] = True
                result["fix_hint"] = (
                    "Python can reach the TV port while stock `adb` failed — macOS Local Network privacy is blocking `adb`. "
                    "Allow Terminal in System Settings → Privacy & Security → Local Network, OR use Python `adb-shell` in a local venv."
                )
    return result


def launcher_check(transport: AdbTransport, db: Dict[str, Any]) -> Dict[str, Any]:
    """Check SDK level, current HOME handlers, setupwraith trap, and installed replacement launchers."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        f_sdk = pool.submit(transport.shell, "getprop ro.build.version.sdk")
        f_home = pool.submit(
            transport.shell,
            "cmd package query-activities -a android.intent.action.MAIN -c android.intent.category.HOME",
        )
        f_res = pool.submit(
            transport.shell,
            "cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN",
        )
        f_pkgs = pool.submit(transport.shell, "pm list packages")
        sdk_r, home_r, res_r, pkgs_r = f_sdk.result(), f_home.result(), f_res.result(), f_pkgs.result()

    sdk_int = int(sdk_r.stdout.strip()) if sdk_r.stdout.strip().isdigit() else None
    installed = set(parse_pm_list_packages(pkgs_r.stdout))
    active_home = parse_home_activity(res_r.stdout)
    home_handlers = sorted(set(re.findall(r"packageName=([A-Za-z_][A-Za-z0-9_.]*)", home_r.stdout)))
    if active_home and active_home not in home_handlers:
        home_handlers.append(active_home)

    repl_info = db.get("launcher_packages", {}).get("replacements", {})
    installed_replacements = [
        {"key": k, "package": v["package"], "name": v["name"]}
        for k, v in repl_info.items()
        if v["package"] in installed
    ]
    setupwraith_present = "com.google.android.tungsten.setupwraith" in installed

    return {
        "sdk_int": sdk_int,
        "supports_modern_custom_launcher": (sdk_int is None or sdk_int >= 26),
        "active_home_package": active_home,
        "home_handlers": home_handlers,
        "installed_replacements": installed_replacements,
        "setupwraith_present": setupwraith_present,
        "warning": (
            "SDK < 26 (Android 8.0) cannot install modern custom launchers (minSdk 26). Keep stock launcher cleanly debloated."
            if (sdk_int is not None and sdk_int < 26)
            else ""
        ),
    }


def launcher_install_apk(transport: AdbTransport, apk_path: pathlib.Path) -> Dict[str, Any]:
    """Install a launcher APK using `adb push` + `pm install -r` (avoids Android 14 `adb install` hang)."""
    if not apk_path.exists():
        raise FileNotFoundError(f"APK not found: {apk_path}")
    remote = f"/data/local/tmp/{apk_path.name}"
    pr = transport.push(apk_path, remote)
    if pr.returncode != 0:
        return {"installed": False, "stage": "push", "error": (pr.stderr or pr.stdout).strip()}
    ir = transport.shell(f"pm install -r {shlex.quote(remote)}", timeout=120)
    transport.shell(f"rm -f {shlex.quote(remote)}")
    out = (ir.stdout + "\n" + ir.stderr).strip()
    ok = ir.returncode == 0 and "Success" in out
    wall = ""
    if "INSTALL_FAILED_VERIFICATION_FAILURE" in out:
        wall = "China-market/OEM sideload lock detected (`INSTALL_FAILED_VERIFICATION_FAILURE`). Stop launcher install and keep stock launcher cleanly debloated."
    elif "INSTALL_FAILED_OLDER_SDK" in out:
        wall = "TV Android SDK is older than this APK's minSdk (`INSTALL_FAILED_OLDER_SDK`). Keep stock launcher."
    return {"installed": ok, "output": out, "hardware_wall": wall}


def is_package_focused(dumpsys_output: str, pkg: str) -> bool:
    """Return True only if `pkg` is the active focused/resumed activity, not merely in the backstack."""
    focus_re = re.compile(r"\b(?:mFocusedApp|mResumedActivity|topResumedActivity)\b")
    pkg_re = re.compile(rf"(?<![A-Za-z0-9_.]){re.escape(pkg)}/")
    for line in dumpsys_output.splitlines():
        if focus_re.search(line) and pkg_re.search(line):
            return True
    return False


def launcher_switch(
    transport: AdbTransport,
    new_home_pkg: str,
    approved: bool,
) -> Dict[str, Any]:
    """Safely switch default HOME activity and verify `mFocusedApp`/`mResumedActivity`/`topResumedActivity` focuses it."""
    if not approved:
        raise PermissionError("Refusing to change default HOME launcher without --approve.")
    if not validate_package_name(new_home_pkg):
        raise ValueError(f"Invalid package name: {new_home_pkg}")
    set_r = transport.shell(f"cmd package set-home-activity {new_home_pkg}")
    transport.shell("input keyevent KEYCODE_HOME")
    focus_r = transport.shell("dumpsys activity activities")
    focused_match = is_package_focused(focus_r.stdout, new_home_pkg)
    res_home = parse_home_activity(
        transport.shell(
            "cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN"
        ).stdout
    )
    verified = (res_home == new_home_pkg) and focused_match
    return {
        "requested_home": new_home_pkg,
        "set_home_rc": set_r.returncode,
        "resolved_home": res_home,
        "focused_in_dumpsys": focused_match,
        "verified": verified,
        "safe_to_disable_stock_launcher": verified,
        "note": (
            "Verified focused! It is now safe to disable the stock launcher (pass --replacement-home-verified)."
            if verified
            else "Takeover NOT confirmed focused (some Google TV/OEM builds keep setupwraith or stock launcher). Do NOT disable the stock launcher yet."
        ),
    }


def verify_reboot(
    transport: AdbTransport,
    apply_result: Dict[str, Any],
    kept_apps: Sequence[str],
    expected_home: Optional[str] = None,
) -> Dict[str, Any]:
    """Post-reboot drift check: detect firmware-re-enabled packages, setupwraith takeover, and re-verify kept apps."""
    cur_disabled = set(parse_pm_list_packages(transport.shell("pm list packages -d").stdout))
    expected_disabled = {p["package"] for p in apply_result.get("disabled_packages", [])}
    firmware_reenabled = sorted(expected_disabled - cur_disabled)

    active_home = parse_home_activity(
        transport.shell(
            "cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN"
        ).stdout
    )
    setupwraith_took_over = active_home == "com.google.android.tungsten.setupwraith"
    kept_ok, kept_results = verify_kept_apps(transport, kept_apps) if kept_apps else (True, [])

    return {
        "verified_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "expected_disabled_count": len(expected_disabled),
        "still_disabled_count": len(expected_disabled & cur_disabled),
        "firmware_reenabled_packages": firmware_reenabled,
        "active_home_after_reboot": active_home,
        "setupwraith_took_over": setupwraith_took_over,
        "home_matches_expected": (not expected_home) or (active_home == expected_home),
        "kept_apps_all_ok": kept_ok,
        "kept_apps_results": kept_results,
        "honest_notes": (
            [
                f"Firmware automatically re-enabled {len(firmware_reenabled)} package(s) on boot ({', '.join(firmware_reenabled)}). "
                "Do not loop trying to disable them again; record them as an OS/firmware wall."
            ]
            if firmware_reenabled
            else []
        )
        + (
            ["Google TV Setup Wizard (`com.google.android.tungsten.setupwraith`) reclaimed Home after reboot — disable it and re-verify."]
            if setupwraith_took_over
            else []
        ),
    }


def detect_tv(
    brand: str,
    model: str,
    os_name: str,
    host: Optional[str] = None,
    port: int = 5555,
    transport: Optional[AdbTransport] = None,
) -> Dict[str, Any]:
    platform = normalize_platform(os_name, brand)
    adb_supported = platform in ADB_PLATFORMS
    setup_guide = get_setup_guide(brand, model, os_name)
    info: Dict[str, Any] = {
        "brand": brand,
        "model": model,
        "os_input": os_name,
        "platform": platform,
        "adb_supported": adb_supported,
        "settings_only": platform in SETTINGS_ONLY_PLATFORMS,
        "network_layer_supported": True,
        "launcher_replacement_supported": adb_supported,
        "honest_limits": HONEST_OS_LIMITS.get(platform, ""),
        "setup_instructions": setup_guide,
        "adb_probe": None,
    }

    if not adb_supported:
        info["recommended_flow"] = "settings_and_network_only"
        return info

    info["recommended_flow"] = "adb_full_debloat"
    if not host and transport is None:
        info["next_step"] = (
            "Provide the TV IP address (--host <IP>) after enabling Developer Options > USB/Wireless debugging."
        )
        return info

    adb = transport or AdbTransport(f"{host}:{port}")
    conn = adb.connect()
    if conn.returncode != 0 and "connected" not in conn.stdout.lower():
        probe: Dict[str, Any] = {
            "connected": False,
            "error": (conn.stderr or conn.stdout).strip(),
        }
        if "no route to host" in (conn.stderr + conn.stdout).lower():
            probe["macos_hint"] = (
                "macOS Local Network privacy may be blocking stock adb. "
                "Use Python `adb-shell` in a local venv or allow Terminal in System Settings > Privacy & Security > Local Network."
            )
        info["adb_probe"] = probe
        return info

    props = {}
    for key in (
        "ro.product.manufacturer",
        "ro.product.model",
        "ro.build.version.release",
        "ro.build.version.sdk",
    ):
        r = adb.shell(f"getprop {key}")
        props[key] = r.stdout.strip()

    sdk_int = int(props["ro.build.version.sdk"]) if props["ro.build.version.sdk"].isdigit() else None
    conn_r = adb.shell("dumpsys connectivity")
    transports = sorted(set(re.findall(r"Transports:\s*([A-Z_]+)", conn_r.stdout)))
    usb_r = adb.shell("dumpsys usb")
    usb_host = "host_connected=true" in usb_r.stdout
    home_r = adb.shell("cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN")
    active_home = parse_home_activity(home_r.stdout)

    if sdk_int is not None and sdk_int < 26:
        info["launcher_replacement_supported"] = False
        info["honest_limits"] = (
            f"Android SDK {sdk_int} (< 26 / Android 8.0) cannot install modern custom launchers (minSdk 26). "
            "Debloat + animation tuning + DNS blocking will still work; keep the stock launcher."
        )

    info["adb_probe"] = {
        "connected": True,
        "target": adb.target,
        "properties": props,
        "sdk_int": sdk_int,
        "network_transports": transports,
        "usb_host_connected": usb_host,
        "active_home_package": active_home,
    }
    return info


def classify_packages(
    installed: Sequence[str],
    disabled: Sequence[str],
    db: Dict[str, Any],
    active_home: Optional[str] = None,
    keep_apps: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    disabled_set = set(disabled)
    keep_set = set(keep_apps or [])
    buckets_out: Dict[str, List[Dict[str, Any]]] = {
        "1_telemetry_acr": [],
        "2_oem_ads_recommendations": [],
        "3_background_duplicate": [],
        "4_preloaded_apps": [],
        "5_depends_on_user": [],
        "6_untouchable": [],
        "unknown_needs_review": [],
    }

    known_lookup: Dict[str, Tuple[str, str]] = {}
    for bkey, bval in db.get("buckets", {}).items():
        for pkg, desc in bval.get("packages", {}).items():
            known_lookup[pkg] = (bkey, desc)

    for pkg in sorted(set(installed)):
        entry = {
            "package": pkg,
            "already_disabled": pkg in disabled_set,
            "kept_by_user": pkg in keep_set,
        }
        untouch, reason = is_untouchable(pkg, db, active_home=active_home, replacement_home_verified=False)
        if untouch:
            entry["description"] = reason
            buckets_out["6_untouchable"].append(entry)
            continue
        if pkg in keep_set:
            entry["description"] = known_lookup.get(pkg, ("", "User-selected kept app"))[1]
            buckets_out["5_depends_on_user"].append(entry)
            continue
        if pkg in known_lookup:
            bkey, desc = known_lookup[pkg]
            entry["description"] = desc
            buckets_out[bkey].append(entry)
        else:
            entry["description"] = "Unknown package — inspect with `dumpsys package <pkg>` before disabling"
            buckets_out["unknown_needs_review"].append(entry)

    return buckets_out


def build_plan(
    transport: AdbTransport,
    db: Dict[str, Any],
    keep_apps: Sequence[str],
    launcher_choice: str = "stock_clean",
    animation_profile: str = "animation_snappy",
    privacy_defaults: bool = True,
    private_dns_host: Optional[str] = None,
    deep_inspect: bool = True,
    turbo_runtime: bool = True,
) -> Dict[str, Any]:
    # Parallel read-only collection (4-5x faster over Wi-Fi ADB)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        f_all = pool.submit(transport.shell, "pm list packages -f")
        f_dis = pool.submit(transport.shell, "pm list packages -d")
        f_home = pool.submit(
            transport.shell,
            "cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN",
        )
        f_mem = pool.submit(transport.shell, "dumpsys meminfo")
        f_sdk = pool.submit(transport.shell, "getprop ro.build.version.sdk")
        all_r, dis_r, home_r, mem_r, sdk_r = (
            f_all.result(),
            f_dis.result(),
            f_home.result(),
            f_mem.result(),
            f_sdk.result(),
        )

    installed = parse_pm_list_packages(all_r.stdout)
    disabled = parse_pm_list_packages(dis_r.stdout)
    active_home = parse_home_activity(home_r.stdout)
    mem_summary = parse_meminfo(mem_r.stdout)
    ram_by_pkg = tv_intel.parse_meminfo_by_package(mem_r.stdout)
    sdk_int = int(sdk_r.stdout.strip()) if sdk_r.stdout.strip().isdigit() else None
    keep_apps = resolve_keep_apps(keep_apps, installed_packages=installed)

    classified = classify_packages(installed, disabled, db, active_home=active_home, keep_apps=keep_apps)

    # Static manifest intelligence on unknown packages (NEVER launches them)
    deep_auto_locked: List[Dict[str, Any]] = []
    deep_high_conf_bloat: List[Dict[str, Any]] = []
    if deep_inspect and classified["unknown_needs_review"]:
        unknown_active = [u for u in classified["unknown_needs_review"] if not u["already_disabled"]]

        def _inspect_one(item: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
            pkg = item["package"]
            dump = transport.shell(f"dumpsys package {pkg}").stdout
            analysis = tv_intel.analyze_package_manifest(pkg, dump, ram_mb=ram_by_pkg.get(pkg, 0.0))
            return item, analysis

        remaining_unknown: List[Dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            for item, analysis in pool.map(_inspect_one, unknown_active):
                item["ram_mb"] = analysis["ram_mb"]
                item["manifest_analysis"] = analysis
                if analysis["auto_untouchable"]:
                    item["description"] = "AUTO-LOCKED (manifest): " + "; ".join(analysis["lock_reasons"])
                    classified["6_untouchable"].append(item)
                    deep_auto_locked.append(item)
                elif analysis["bloat_score"] >= 60:
                    item["description"] = (
                        f"High-confidence background bloat (score {analysis['bloat_score']}/100): "
                        + "; ".join(analysis["bloat_reasons"])
                    )
                    deep_high_conf_bloat.append(item)
                    remaining_unknown.append(item)
                else:
                    remaining_unknown.append(item)
        # Keep already-disabled unknowns + remaining unknowns
        already_dis_unknown = [u for u in classified["unknown_needs_review"] if u["already_disabled"]]
        classified["unknown_needs_review"] = sorted(
            already_dis_unknown + remaining_unknown,
            key=lambda x: (-x.get("manifest_analysis", {}).get("bloat_score", 0), -x.get("ram_mb", 0.0)),
        )

    # Default disable candidates: buckets 1, 2, 3 (plus high-confidence manifest bloat), ranked by RAM impact
    packages_to_disable: List[Dict[str, Any]] = []
    seen_disable: Set[str] = set()
    for bkey in ("1_telemetry_acr", "2_oem_ads_recommendations", "3_background_duplicate"):
        for item in classified[bkey]:
            if not item["already_disabled"] and not item["kept_by_user"]:
                pkg = item["package"]
                seen_disable.add(pkg)
                packages_to_disable.append(
                    {
                        "package": pkg,
                        "bucket": bkey,
                        "ram_mb": ram_by_pkg.get(pkg, 0.0),
                        "description": item["description"],
                    }
                )
    for item in deep_high_conf_bloat:
        pkg = item["package"]
        if pkg not in seen_disable and pkg not in keep_apps:
            seen_disable.add(pkg)
            packages_to_disable.append(
                {
                    "package": pkg,
                    "bucket": "auto_manifest_bloat",
                    "ram_mb": item.get("ram_mb", 0.0),
                    "description": item["description"],
                }
            )
    packages_to_disable.sort(key=lambda x: (-float(x.get("ram_mb", 0.0)), x["bucket"], x["package"]))

    settings_to_apply: List[Dict[str, str]] = []
    if privacy_defaults:
        settings_to_apply.extend(db.get("privacy_settings", {}).get("android_tv", []))
    if animation_profile in db.get("privacy_settings", {}):
        settings_to_apply.extend(db["privacy_settings"][animation_profile])

    # Runtime turbo settings (RAM-aware cached process cap + Android 11+ cgroup freezer)
    if turbo_runtime:
        total_ram = mem_summary.get("ram_total_mb") or 2048.0
        max_cached = 4 if total_ram <= 2200.0 else 6
        settings_to_apply.append(
            {
                "namespace": "global",
                "key": "activity_manager_constants",
                "value": f"max_cached_processes={max_cached}",
                "description": f"Cap cached background processes to {max_cached} (prevents zRAM/LMKD thrashing on {int(total_ram)} MB TV)",
            }
        )
        if sdk_int is None or sdk_int >= 30:
            settings_to_apply.append(
                {
                    "namespace": "global",
                    "key": "cached_apps_freezer",
                    "value": "enabled",
                    "description": "Freeze cached background apps via Linux cgroups (0% background CPU while keeping instant resume)",
                }
            )

    if private_dns_host:
        settings_to_apply.append(
            {
                "namespace": "global",
                "key": "private_dns_specifier",
                "value": private_dns_host,
                "description": f"Set Android Private DNS hostname to {private_dns_host}",
            }
        )
        settings_to_apply.append(
            {
                "namespace": "global",
                "key": "private_dns_mode",
                "value": "hostname",
                "description": "Enable strict Private DNS over TLS",
            }
        )

    # Background throttle (appops + standby-bucket) & ART AOT pre-compilation for kept apps
    background_throttle_apps: List[str] = []
    aot_compile_apps: List[Dict[str, str]] = []
    if turbo_runtime:
        for pkg in keep_apps:
            untouch, _ = is_untouchable(pkg, db, active_home=active_home)
            if not untouch:
                background_throttle_apps.append(pkg)
                aot_compile_apps.append({"package": pkg, "mode": "speed-profile"})
        repl_map = db.get("launcher_packages", {}).get("replacements", {})
        if launcher_choice in repl_map:
            aot_compile_apps.append({"package": repl_map[launcher_choice]["package"], "mode": "speed"})

    estimated_ram_reclaim_mb = round(sum(float(p.get("ram_mb", 0.0)) for p in packages_to_disable), 1)

    plan = {
        "schema_version": 2,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target": transport.target,
        "sdk_int": sdk_int,
        "ram_total_mb": mem_summary.get("ram_total_mb"),
        "estimated_ram_reclaim_mb": estimated_ram_reclaim_mb,
        "active_home_before": active_home,
        "launcher_choice": launcher_choice,
        "keep_apps": list(keep_apps),
        "packages_to_disable": packages_to_disable,
        "settings_to_apply": settings_to_apply,
        "background_throttle_apps": background_throttle_apps,
        "aot_compile_apps": aot_compile_apps,
        "auto_locked_by_manifest": [x["package"] for x in deep_auto_locked],
        "trim_caches": True,
        "classified_summary": {k: len(v) for k, v in classified.items()},
        "classified": classified,
    }
    return plan


def format_plan_markdown(plan: Dict[str, Any]) -> str:
    lines = [
        "# TV Debloat Plan (Awaiting Approval)",
        "",
        f"- **Target:** `{plan.get('target', 'non-adb')}`",
        f"- **Current Home Launcher:** `{plan.get('active_home_before') or 'unknown'}`",
        f"- **Requested Home Screen:** `{plan.get('launcher_choice')}`",
        f"- **Kept Apps (verified after every batch):** {', '.join(plan.get('keep_apps', [])) or '(none specified)'}",
        "",
        "## 1. Packages to Disable (`pm disable-user --user 0`, never uninstalled)",
        "",
    ]
    pkgs = plan.get("packages_to_disable", [])
    if not pkgs:
        lines.append("_No packages selected to disable._")
    else:
        lines.append("| Package | Category | Live RAM (MB) | What it does |")
        lines.append("|---|---|---|---|")
        for p in pkgs:
            ram = f"{p.get('ram_mb', 0.0):.1f}" if p.get("ram_mb") else "—"
            lines.append(f"| `{p['package']}` | {p['bucket']} | {ram} | {p['description']} |")
    lines.extend(["", "## 2. Settings & Runtime Performance", ""])
    sets = plan.get("settings_to_apply", [])
    if not sets:
        lines.append("_No settings selected._")
    else:
        lines.append("| Table | Key | New Value | What it does |")
        lines.append("|---|---|---|---|")
        for s in sets:
            lines.append(f"| `{s['namespace']}` | `{s['key']}` | `{s['value']}` | {s['description']} |")
    bg_apps = plan.get("background_throttle_apps", [])
    aot_apps = plan.get("aot_compile_apps", [])
    if bg_apps or aot_apps:
        lines.extend(["", "## 3. Turbo Runtime Optimizations (100% Reversible)", ""])
        if bg_apps:
            lines.append(
                f"- **Idle Background Throttle (`appops` + `standby-bucket=restricted`):** {', '.join(f'`{p}`' for p in bg_apps)} — keeps 4K playback intact while cutting idle background RAM/CPU to ~0."
            )
        if aot_apps:
            aot_summary = ", ".join(f"`{a['package']}` ({a['mode']})" for a in aot_apps)
            lines.append(
                f"- **ART AOT Pre-Compilation (`cmd package compile`):** {aot_summary} — pre-compiles hot paths to native ARM code for faster cold launch."
            )
    lines.extend(
        [
            "",
            "## 4. Safety & Undo Guarantee",
            "- Full snapshot saved before any change (packages, settings, appops, standby buckets, AOT state, home activity).",
            "- Batches of at most 10 packages; kept apps launch-checked after every batch with automatic rollback + O(log N) bisection to isolate any single offending dependency.",
            "- One-command undo restores every package state, setting, animation scale, appops/standby state, AOT profile, and home activity exactly.",
            "",
            "**No changes have been made yet. Approve this plan to apply.**",
            "",
        ]
    )
    return "\n".join(lines)


def take_snapshot(
    transport: AdbTransport,
    out_dir: pathlib.Path,
    tracked_runtime_apps: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        f_all = pool.submit(transport.shell, "pm list packages -f")
        f_dis = pool.submit(transport.shell, "pm list packages -d")
        f_prop = pool.submit(transport.shell, "getprop")
        f_home = pool.submit(
            transport.shell,
            "cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN",
        )
        f_sets = {ns: pool.submit(transport.shell, f"settings list {ns}") for ns in ("global", "secure", "system")}

        all_r, dis_r, prop_r, home_r = f_all.result(), f_dis.result(), f_prop.result(), f_home.result()
        settings_tables: Dict[str, Dict[str, str]] = {}
        for ns, fut in f_sets.items():
            sr = fut.result()
            (out_dir / f"settings-{ns}.txt").write_text(sr.stdout, encoding="utf-8")
            settings_tables[ns] = parse_settings_list(sr.stdout)

    (out_dir / "packages-all.txt").write_text(all_r.stdout, encoding="utf-8")
    (out_dir / "packages-disabled.txt").write_text(dis_r.stdout, encoding="utf-8")
    (out_dir / "getprop.txt").write_text(prop_r.stdout, encoding="utf-8")
    (out_dir / "home-activity.txt").write_text(home_r.stdout, encoding="utf-8")

    # Capture appops & standby buckets for tracked apps so runtime turbo is 100% reversible
    appops_before: Dict[str, Dict[str, str]] = {}
    standby_before: Dict[str, str] = {}
    for pkg in sorted(set(tracked_runtime_apps or [])):
        if not validate_package_name(pkg):
            continue
        ops_r = transport.shell(f"cmd appops get {pkg}")
        ops_map: Dict[str, str] = {}
        for op in ("RUN_IN_BACKGROUND", "RUN_ANY_IN_BACKGROUND"):
            m = re.search(rf"{op}:\s*([a-z]+)", ops_r.stdout)
            ops_map[op] = m.group(1) if m else "allow"
        appops_before[pkg] = ops_map
        sb_r = transport.shell(f"am get-standby-bucket {pkg}")
        sb_val = sb_r.stdout.strip().splitlines()[-1].strip() if sb_r.stdout.strip() else "active"
        standby_before[pkg] = sb_val

    installed = parse_pm_list_packages(all_r.stdout)
    disabled = parse_pm_list_packages(dis_r.stdout)
    active_home = parse_home_activity(home_r.stdout)

    snapshot = {
        "schema_version": 2,
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target": transport.target,
        "installed_packages": installed,
        "disabled_packages": disabled,
        "enabled_packages": sorted(set(installed) - set(disabled)),
        "active_home_package": active_home,
        "settings": settings_tables,
        "appops": appops_before,
        "standby_buckets": standby_before,
        "aot_compiled_packages": [],
        "animation_scales": {
            k: settings_tables["global"].get(k)
            for k in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale")
        },
        "private_dns": {
            "private_dns_mode": settings_tables["global"].get("private_dns_mode"),
            "private_dns_specifier": settings_tables["global"].get("private_dns_specifier"),
        },
    }
    (out_dir / "snapshot.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")

    undo_script = out_dir / "undo.sh"
    undo_script.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        f"python3 {shlex.quote(str(pathlib.Path(__file__).resolve()))} undo "
        f"{shlex.quote(str(out_dir.resolve()))} --target {shlex.quote(transport.target)}\n",
        encoding="utf-8",
    )
    os.chmod(undo_script, 0o755)
    return snapshot


def verify_kept_apps(
    transport: AdbTransport,
    kept_apps: Sequence[str],
) -> Tuple[bool, List[Dict[str, Any]]]:
    """Launch each kept app and verify it starts cleanly without crashing."""
    results: List[Dict[str, Any]] = []
    all_ok = True
    for pkg in kept_apps:
        if not validate_package_name(pkg):
            results.append({"package": pkg, "ok": False, "error": "invalid package name"})
            all_ok = False
            continue
        # Resolve launchable activity first, fall back to monkey
        resolve_r = transport.shell(f"cmd package resolve-activity --brief {pkg}")
        activity = None
        for line in resolve_r.stdout.splitlines():
            line = line.strip()
            if "/" in line and pkg in line:
                activity = line
                break
        if activity:
            launch_r = transport.shell(f"am start -W -n {activity}")
            launch_ms = parse_am_start_time_ms(launch_r.stdout)
            ok = (
                launch_r.returncode == 0
                and "Error" not in launch_r.stdout
                and "Exception" not in launch_r.stderr
                and (launch_ms is not None or "Status: ok" in launch_r.stdout)
            )
        else:
            launch_r = transport.shell(f"monkey -p {pkg} -c android.intent.category.LEANBACK_LAUNCHER 1")
            launch_ms = None
            ok = launch_r.returncode == 0 and "No activities found" not in launch_r.stdout
        results.append(
            {
                "package": pkg,
                "ok": ok,
                "launch_ms": launch_ms,
                "activity": activity,
                "detail": (launch_r.stdout or launch_r.stderr).strip()[:200],
            }
        )
        if not ok:
            all_ok = False
    return all_ok, results


def _pm_disable_ok(res: CommandResult) -> bool:
    """Confirm `pm disable-user` actually transitioned the package to a disabled state."""
    return res.returncode == 0 and "new state: disabled" in res.stdout.lower()


def _bisect_failing_batch(
    transport: AdbTransport,
    batch_items: List[Dict[str, str]],
    kept_apps: Sequence[str],
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    """O(log N) binary-search bisection on a rolled-back batch to isolate the exact offending package(s).

    Assumes all items in `batch_items` are currently re-enabled before calling.
    Returns (safe_disabled_items, quarantined_items).
    """
    if not batch_items:
        return [], []
    if len(batch_items) == 1:
        item = batch_items[0]
        r = transport.shell(f"pm disable-user --user 0 {item['package']}")
        if not _pm_disable_ok(r):
            return [], [item]
        ok, _ = verify_kept_apps(transport, kept_apps)
        if ok:
            return [item], []
        transport.shell(f"pm enable {item['package']}")
        return [], [item]

    mid = len(batch_items) // 2
    left = batch_items[:mid]
    right = batch_items[mid:]

    # Test left half
    left_applied: List[Dict[str, str]] = []
    for it in left:
        if _pm_disable_ok(transport.shell(f"pm disable-user --user 0 {it['package']}")):
            left_applied.append(it)
    left_ok, _ = verify_kept_apps(transport, kept_apps)
    if left_ok:
        safe_left, bad_left = left_applied, []
    else:
        for it in left_applied:
            transport.shell(f"pm enable {it['package']}")
        safe_left, bad_left = _bisect_failing_batch(transport, left_applied, kept_apps)

    # Test right half (with safe_left remaining disabled)
    right_applied: List[Dict[str, str]] = []
    for it in right:
        if _pm_disable_ok(transport.shell(f"pm disable-user --user 0 {it['package']}")):
            right_applied.append(it)
    right_ok, _ = verify_kept_apps(transport, kept_apps)
    if right_ok:
        safe_right, bad_right = right_applied, []
    else:
        for it in right_applied:
            transport.shell(f"pm enable {it['package']}")
        safe_right, bad_right = _bisect_failing_batch(transport, right_applied, kept_apps)

    return safe_left + safe_right, bad_left + bad_right


def apply_plan(
    transport: AdbTransport,
    plan: Dict[str, Any],
    db: Dict[str, Any],
    run_dir: pathlib.Path,
    approved: bool,
    batch_size: int = 10,
    sync_wait_sec: float = 15.0,
    replacement_home_verified: bool = False,
    bisect_on_failure: bool = True,
) -> Dict[str, Any]:
    if not approved:
        raise PermissionError("Refusing to apply changes without explicit --approve flag.")
    if batch_size < 1 or batch_size > 10:
        raise ValueError("batch_size must be between 1 and 10 (safety limit).")

    run_dir.mkdir(parents=True, exist_ok=True)
    snap_dir = run_dir / "snapshot"
    bg_throttle_apps = list(plan.get("background_throttle_apps", []))
    aot_compile_apps = list(plan.get("aot_compile_apps", []))
    tracked_runtime = sorted(set(bg_throttle_apps + [a["package"] for a in aot_compile_apps if isinstance(a, dict)]))
    snapshot = take_snapshot(transport, snap_dir, tracked_runtime_apps=tracked_runtime)
    active_home = snapshot.get("active_home_package")
    kept_apps = list(plan.get("keep_apps", []))

    # Pre-validate every requested package against untouchable rules
    candidates: List[Dict[str, str]] = []
    skipped_untouchable: List[Dict[str, str]] = []
    for item in plan.get("packages_to_disable", []):
        pkg = item["package"] if isinstance(item, dict) else str(item)
        desc = item.get("description", "") if isinstance(item, dict) else ""
        if pkg in kept_apps:
            skipped_untouchable.append({"package": pkg, "reason": "In user keep_apps list"})
            continue
        untouch, reason = is_untouchable(
            pkg,
            db,
            active_home=active_home,
            replacement_home_verified=replacement_home_verified,
        )
        if untouch:
            skipped_untouchable.append({"package": pkg, "reason": reason})
            continue
        candidates.append({"package": pkg, "description": desc})

    disabled_ok: List[Dict[str, str]] = []
    rolled_back_batches: List[Dict[str, Any]] = []
    auto_quarantined: List[Dict[str, str]] = []
    batch_logs: List[Dict[str, Any]] = []

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i : i + batch_size]
        applied_in_batch: List[Dict[str, str]] = []
        cmd_errors: List[Dict[str, str]] = []
        for item in batch:
            pkg = item["package"]
            # One pm command per shell call (never chained)
            r = transport.shell(f"pm disable-user --user 0 {pkg}")
            if _pm_disable_ok(r):
                applied_in_batch.append(item)
            else:
                detail = (r.stderr or r.stdout).strip() or f"rc={r.returncode} without 'new state: disabled'"
                cmd_errors.append({"package": pkg, "error": detail})

        kept_ok, kept_results = verify_kept_apps(transport, kept_apps) if kept_apps else (True, [])
        batch_entry: Dict[str, Any] = {
            "batch_index": (i // batch_size) + 1,
            "requested": [x["package"] for x in batch],
            "applied": [x["package"] for x in applied_in_batch],
            "errors": cmd_errors,
            "kept_apps_verified": kept_ok,
            "kept_apps_results": kept_results,
            "rolled_back": False,
        }
        if not kept_ok:
            # Automatically roll back the entire batch first!
            rollback_results = []
            for item in applied_in_batch:
                rb = transport.shell(f"pm enable {item['package']}")
                rollback_results.append({"package": item["package"], "rc": rb.returncode})
            batch_entry["rolled_back"] = True
            batch_entry["rollback_results"] = rollback_results
            if bisect_on_failure and len(applied_in_batch) > 1:
                safe_items, bad_items = _bisect_failing_batch(transport, applied_in_batch, kept_apps)
                batch_entry["bisected"] = True
                batch_entry["bisect_safe_disabled"] = [x["package"] for x in safe_items]
                batch_entry["bisect_quarantined"] = [x["package"] for x in bad_items]
                disabled_ok.extend(safe_items)
                auto_quarantined.extend(bad_items)
            else:
                auto_quarantined.extend(applied_in_batch)
            rolled_back_batches.append(batch_entry)
        else:
            disabled_ok.extend(applied_in_batch)
        batch_logs.append(batch_entry)

    settings_applied: List[Dict[str, Any]] = []
    modified_settings_seen: Set[Tuple[str, str]] = set()
    modified_settings: List[Dict[str, Any]] = []
    for s in plan.get("settings_to_apply", []):
        ns = s["namespace"]
        key = s["key"]
        val = str(s["value"])
        if ns not in ("global", "secure", "system"):
            continue
        if not re.match(r"^[A-Za-z0-9_.-]+$", key):
            continue
        prev_val = snapshot["settings"].get(ns, {}).get(key)
        r = transport.shell(f"settings put {ns} {key} {shlex.quote(val)}")
        ok = r.returncode == 0
        if ok and (ns, key) not in modified_settings_seen:
            modified_settings_seen.add((ns, key))
            modified_settings.append({"namespace": ns, "key": key, "original": prev_val})
        settings_applied.append(
            {
                "namespace": ns,
                "key": key,
                "previous": prev_val,
                "value": val,
                "description": s.get("description", ""),
                "ok": ok,
            }
        )

    # Apply reversible idle background throttle (appops + standby-bucket) for kept streaming apps
    throttled_apps: List[Dict[str, Any]] = []
    for pkg in bg_throttle_apps:
        if not validate_package_name(pkg):
            continue
        r1 = transport.shell(f"cmd appops set {pkg} RUN_IN_BACKGROUND ignore")
        r2 = transport.shell(f"cmd appops set {pkg} RUN_ANY_IN_BACKGROUND ignore")
        r3 = transport.shell(f"am set-standby-bucket {pkg} restricted")
        throttled_apps.append(
            {
                "package": pkg,
                "appops_ok": (r1.returncode == 0 and r2.returncode == 0),
                "standby_ok": (r3.returncode == 0),
            }
        )

    # Apply reversible ART AOT pre-compilation for kept apps & replacement launcher
    aot_compiled: List[Dict[str, Any]] = []
    for item in aot_compile_apps:
        pkg = item["package"] if isinstance(item, dict) else str(item)
        mode = item.get("mode", "speed-profile") if isinstance(item, dict) else "speed-profile"
        if not validate_package_name(pkg) or mode not in ("speed-profile", "speed", "quicken"):
            continue
        r = transport.shell(f"cmd package compile -m {mode} -f {pkg}", timeout=120)
        aot_compiled.append({"package": pkg, "mode": mode, "ok": r.returncode == 0})

    snapshot["modified_settings"] = modified_settings
    if aot_compiled:
        snapshot["aot_compiled_packages"] = [a["package"] for a in aot_compiled if a["ok"]]
    (snap_dir / "snapshot.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")

    cache_trimmed = False
    if plan.get("trim_caches"):
        tr = transport.shell("pm trim-caches 999G")
        cache_trimmed = tr.returncode == 0

    # Persist package state before any reboot (Android WRITE_SETTINGS_DELAY ~10s)
    transport.shell("sync")
    if sync_wait_sec > 0:
        time.sleep(sync_wait_sec)

    result = {
        "schema_version": 2,
        "applied_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target": transport.target,
        "snapshot_dir": str(snap_dir.resolve()),
        "undo_command": str((snap_dir / "undo.sh").resolve()),
        "disabled_packages": disabled_ok,
        "skipped_untouchable": skipped_untouchable,
        "rolled_back_batches": rolled_back_batches,
        "auto_quarantined_packages": auto_quarantined,
        "batches": batch_logs,
        "settings_applied": settings_applied,
        "background_throttled_apps": throttled_apps,
        "aot_compiled_apps": aot_compiled,
        "cache_trimmed": cache_trimmed,
    }
    (run_dir / "apply-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (run_dir / "disabled.txt").write_text(
        "\n".join(x["package"] for x in disabled_ok) + ("\n" if disabled_ok else ""),
        encoding="utf-8",
    )
    return result


def undo_snapshot(
    transport: AdbTransport,
    snapshot_dir: pathlib.Path,
    sync_wait_sec: float = 2.0,
) -> Dict[str, Any]:
    """Restore every package state, setting, and home activity to the exact snapshot."""
    snap_path = snapshot_dir / "snapshot.json"
    snapshot = json.loads(snap_path.read_text(encoding="utf-8"))

    # 1. Restore package enable/disable state
    cur_dis_r = transport.shell("pm list packages -d")
    cur_disabled = set(parse_pm_list_packages(cur_dis_r.stdout))
    orig_disabled = set(snapshot.get("disabled_packages", []))
    orig_enabled = set(snapshot.get("enabled_packages", []))

    re_enabled: List[str] = []
    re_disabled: List[str] = []
    errors: List[str] = []

    for pkg in sorted(cur_disabled & orig_enabled):
        r = transport.shell(f"pm enable {pkg}")
        if r.returncode == 0:
            re_enabled.append(pkg)
        else:
            errors.append(f"pm enable {pkg}: {(r.stderr or r.stdout).strip()}")

    for pkg in sorted(orig_disabled - cur_disabled):
        r = transport.shell(f"pm disable-user --user 0 {pkg}")
        if r.returncode == 0:
            re_disabled.append(pkg)
        else:
            errors.append(f"pm disable-user {pkg}: {(r.stderr or r.stdout).strip()}")

    # 2. Restore ONLY settings modified by apply_plan (when recorded) so OS-drifted settings are never clobbered.
    settings_restored: List[Dict[str, Any]] = []
    orig_settings: Dict[str, Dict[str, str]] = snapshot.get("settings", {})
    tracked_settings: Optional[List[Dict[str, Any]]] = snapshot.get("modified_settings")

    if tracked_settings is not None:
        affected_ns = sorted({entry["namespace"] for entry in tracked_settings if entry.get("namespace") in ("global", "secure", "system")})
        cur_tables = {ns: parse_settings_list(transport.shell(f"settings list {ns}").stdout) for ns in affected_ns}
        for entry in tracked_settings:
            ns = entry["namespace"]
            key = entry["key"]
            orig_val = entry.get("original")
            if ns not in cur_tables:
                continue
            cur_val = cur_tables[ns].get(key)
            if cur_val == orig_val:
                continue
            if orig_val is None:
                r = transport.shell(f"settings delete {ns} {key}")
                settings_restored.append({"namespace": ns, "key": key, "action": "delete", "ok": r.returncode == 0})
            else:
                r = transport.shell(f"settings put {ns} {key} {shlex.quote(str(orig_val))}")
                settings_restored.append(
                    {"namespace": ns, "key": key, "action": "put", "value": orig_val, "ok": r.returncode == 0}
                )
    else:
        for ns in ("global", "secure", "system"):
            cur_table = parse_settings_list(transport.shell(f"settings list {ns}").stdout)
            orig_table = orig_settings.get(ns, {})
            all_keys = set(cur_table.keys()) | set(orig_table.keys())
            for key in sorted(all_keys):
                cur_val = cur_table.get(key)
                orig_val = orig_table.get(key)
                if cur_val == orig_val:
                    continue
                if orig_val is None:
                    r = transport.shell(f"settings delete {ns} {key}")
                    settings_restored.append({"namespace": ns, "key": key, "action": "delete", "ok": r.returncode == 0})
                else:
                    r = transport.shell(f"settings put {ns} {key} {shlex.quote(orig_val)}")
                    settings_restored.append(
                        {"namespace": ns, "key": key, "action": "put", "value": orig_val, "ok": r.returncode == 0}
                    )

    # 3. Restore appops, standby buckets, and reset ART AOT profiles
    appops_restored: List[Dict[str, Any]] = []
    for pkg, ops_map in snapshot.get("appops", {}).items():
        for op, mode in ops_map.items():
            r = transport.shell(f"cmd appops set {pkg} {op} {mode}")
            appops_restored.append({"package": pkg, "op": op, "mode": mode, "ok": r.returncode == 0})

    standby_restored: List[Dict[str, Any]] = []
    for pkg, bucket in snapshot.get("standby_buckets", {}).items():
        r = transport.shell(f"am set-standby-bucket {pkg} {bucket}")
        standby_restored.append({"package": pkg, "bucket": bucket, "ok": r.returncode == 0})

    aot_reset: List[str] = []
    for pkg in snapshot.get("aot_compiled_packages", []):
        r = transport.shell(f"cmd package compile --reset {pkg}")
        if r.returncode == 0:
            aot_reset.append(pkg)

    # 4. Restore active home activity if changed
    orig_home = snapshot.get("active_home_package")
    cur_home = parse_home_activity(
        transport.shell(
            "cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN"
        ).stdout
    )
    home_restored = False
    if orig_home and cur_home and cur_home != orig_home:
        r = transport.shell(f"cmd package set-home-activity {orig_home}")
        home_restored = r.returncode == 0

    transport.shell("sync")
    if sync_wait_sec > 0:
        time.sleep(sync_wait_sec)

    # 5. Verify exact snapshot parity (scoped to tracked_settings when recorded)
    post_disabled = set(parse_pm_list_packages(transport.shell("pm list packages -d").stdout))
    pkg_diff = sorted((post_disabled ^ orig_disabled) & (orig_enabled | orig_disabled))
    settings_diffs: List[Dict[str, Any]] = []
    if tracked_settings is not None:
        affected_ns = sorted({entry["namespace"] for entry in tracked_settings if entry.get("namespace") in ("global", "secure", "system")})
        post_tables = {ns: parse_settings_list(transport.shell(f"settings list {ns}").stdout) for ns in affected_ns}
        for entry in tracked_settings:
            ns = entry["namespace"]
            key = entry["key"]
            expected = entry.get("original")
            actual = post_tables.get(ns, {}).get(key)
            if actual != expected:
                settings_diffs.append(
                    {
                        "namespace": ns,
                        "key": key,
                        "expected": expected,
                        "actual": actual,
                    }
                )
    else:
        for ns in ("global", "secure", "system"):
            post_table = parse_settings_list(transport.shell(f"settings list {ns}").stdout)
            orig_table = orig_settings.get(ns, {})
            for key in sorted(set(post_table.keys()) | set(orig_table.keys())):
                if post_table.get(key) != orig_table.get(key):
                    settings_diffs.append(
                        {
                            "namespace": ns,
                            "key": key,
                            "expected": orig_table.get(key),
                            "actual": post_table.get(key),
                        }
                    )

    post_home = parse_home_activity(
        transport.shell(
            "cmd package resolve-activity --brief -c android.intent.category.HOME -a android.intent.action.MAIN"
        ).stdout
    )
    home_matches = (not orig_home) or (post_home == orig_home)
    exact_match = (len(pkg_diff) == 0) and (len(settings_diffs) == 0) and home_matches and (len(errors) == 0)

    return {
        "schema_version": 2,
        "restored_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "snapshot_dir": str(snapshot_dir.resolve()),
        "re_enabled_packages": re_enabled,
        "re_disabled_packages": re_disabled,
        "settings_restored": settings_restored,
        "appops_restored": appops_restored,
        "standby_restored": standby_restored,
        "aot_reset_packages": aot_reset,
        "home_restored": home_restored,
        "errors": errors,
        "verification": {
            "exact_match": exact_match,
            "package_diffs": pkg_diff,
            "settings_diffs": settings_diffs,
            "home_matches": home_matches,
        },
    }


def measure_tv(
    transport: AdbTransport,
    kept_apps: Sequence[str],
    include_boot: bool = False,
    sponsored_rows: Optional[int] = None,
    dns_stats: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    mem = parse_meminfo(transport.shell("dumpsys meminfo").stdout)
    procs = parse_ps_process_count(transport.shell("ps -A").stdout)
    anim = {}
    for k in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        v = transport.shell(f"settings get global {k}").stdout.strip()
        anim[k] = float(v) if re.match(r"^\d+(\.\d+)?$", v) else 1.0

    app_launches: Dict[str, Optional[int]] = {}
    gfx_stats: Dict[str, Dict[str, Optional[float]]] = {}
    for pkg in kept_apps:
        if validate_package_name(pkg):
            transport.shell(f"am force-stop {pkg}")
        ok, res = verify_kept_apps(transport, [pkg])
        app_launches[pkg] = res[0]["launch_ms"] if res else None
        gfx_r = transport.shell(f"dumpsys gfxinfo {pkg}")
        gfx_stats[pkg] = parse_gfxinfo(gfx_r.stdout)

    valid_launches = [v for v in app_launches.values() if isinstance(v, (int, float))]
    avg_launch_ms = round(sum(valid_launches) / len(valid_launches), 1) if valid_launches else None

    p95_vals = [g["ui_frame_p95_ms"] for g in gfx_stats.values() if g.get("ui_frame_p95_ms") is not None]
    jank_vals = [g["janky_frames_pct"] for g in gfx_stats.values() if g.get("janky_frames_pct") is not None]

    cold_boot_sec: Optional[float] = None
    if include_boot:
        t0 = time.monotonic()
        transport.reboot()
        deadline = t0 + 180.0
        time.sleep(5.0)
        while time.monotonic() < deadline:
            transport.connect()
            boot_r = transport.shell("getprop sys.boot_completed")
            if boot_r.stdout.strip() == "1":
                cold_boot_sec = round(time.monotonic() - t0, 2)
                break
            time.sleep(1.5)

    return {
        "schema_version": 1,
        "measured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target": transport.target,
        "cold_boot_sec": cold_boot_sec,
        "avg_app_launch_ms": avg_launch_ms,
        "app_launch_ms": app_launches,
        "animation_scales": anim,
        "ui_frame_p95_ms": round(sum(p95_vals) / len(p95_vals), 2) if p95_vals else None,
        "janky_frames_pct": round(sum(jank_vals) / len(jank_vals), 2) if jank_vals else None,
        "background_processes": procs,
        "ram_used_mb": mem["ram_used_mb"],
        "ram_free_mb": mem["ram_free_mb"],
        "ram_total_mb": mem["ram_total_mb"],
        "tracker_requests_per_hour": dns_stats.get("tracker_requests_per_hour") if dns_stats else None,
        "sponsored_rows": sponsored_rows,
    }


# ---------------------------------------------------------------------------
# DNS blocklist generator & query-log analyzer
# ---------------------------------------------------------------------------


def generate_dns_config(
    platform: str,
    provider: str,
    out_dir: pathlib.Path,
    router: Optional[str] = None,
    tv_ip: str = "192.168.1.50",
    dns_ip: str = "192.168.1.2",
) -> Dict[str, Any]:
    dns_db = load_json_ref("dns-blocklists.json")
    plat = normalize_platform(platform)
    if plat == "googletv":
        plat = "androidtv"
    plat_data = dns_db["platforms"].get(plat, dns_db["platforms"]["androidtv"])
    domains = sorted(set(plat_data["safe_domains"]))
    allowlist = sorted(set(plat_data["allowlist_do_not_block"]))

    out_dir.mkdir(parents=True, exist_ok=True)
    files_written: List[str] = []

    if provider in ("adguard", "all"):
        p = out_dir / f"{plat}-adguard-rules.txt"
        lines = [f"! TV Debloat safe blocklist for {plat} (AdGuard Home)"]
        lines.extend(f"||{d}^" for d in domains)
        lines.append("! Allowlist (do not block — keeps streaming & updates working)")
        lines.extend(f"@@||{d}^" for d in allowlist)
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        files_written.append(str(p))

    if provider in ("pihole", "all"):
        p = out_dir / f"{plat}-pihole-blocklist.txt"
        lines = [f"# TV Debloat safe blocklist for {plat} (Pi-hole)"]
        lines.extend(f"0.0.0.0 {d}" for d in domains)
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        files_written.append(str(p))

        pa = out_dir / f"{plat}-pihole-allowlist.txt"
        pa.write_text("\n".join(allowlist) + "\n", encoding="utf-8")
        files_written.append(str(pa))

    if provider in ("nextdns", "all"):
        p = out_dir / f"{plat}-nextdns-denylist.txt"
        p.write_text("\n".join(domains) + "\n", encoding="utf-8")
        files_written.append(str(p))

    router_files: List[str] = []
    if router:
        router_files = tv_intel.generate_router_dnat(router, tv_ip=tv_ip, dns_server_ip=dns_ip, out_dir=out_dir)
        files_written.extend(router_files)

    upstream = [
        u
        for u in dns_db.get("recommended_upstream_lists", [])
        if "platforms" not in u or plat in u["platforms"] or platform.lower() in u["platforms"]
    ]
    return {
        "platform": plat,
        "provider": provider,
        "blocked_domain_count": len(domains),
        "allowlist_count": len(allowlist),
        "files_written": files_written,
        "router_dnat_files": router_files,
        "recommended_upstream_lists": upstream,
        "hardcoded_dns_note": (
            "Many smart TVs hardcode 8.8.8.8 / 1.1.1.1. Add a router DNAT rule redirecting "
            "TCP/UDP port 53 (and blocking DoT port 853) from the TV's static IP to your local DNS filter."
        ),
    }


def analyze_dns_log(
    log_path: pathlib.Path,
    tv_ip: Optional[str] = None,
    window_hours: float = 1.0,
    platform: str = "androidtv",
) -> Dict[str, Any]:
    """Count total and tracker/ad/ACR DNS queries per hour from AdGuard, Pi-hole, NextDNS, or tcpdump logs."""
    dns_db = load_json_ref("dns-blocklists.json")
    plat = normalize_platform(platform)
    if plat == "googletv":
        plat = "androidtv"
    tracker_domains: Set[str] = set(dns_db.get("common_tracker_patterns", []))
    for pdata in dns_db.get("platforms", {}).values():
        tracker_domains.update(pdata.get("safe_domains", []))

    def _is_tracker(domain: str) -> bool:
        d = domain.lower().strip(".")
        for td in tracker_domains:
            if d == td or d.endswith("." + td):
                return True
        return False

    raw = log_path.read_text(encoding="utf-8", errors="replace").strip()
    total = 0
    allowed_trackers = 0
    blocked_trackers = 0
    top_counts: Dict[str, int] = {}

    # Format 1: JSON / JSONL (AdGuard Home querylog)
    if raw.startswith("{") or raw.startswith("["):
        records: List[Dict[str, Any]] = []
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                records = parsed
            elif isinstance(parsed, dict) and "data" in parsed:
                records = parsed["data"]
            else:
                records = [parsed]
        except json.JSONDecodeError:
            for line in raw.splitlines():
                if line.strip():
                    records.append(json.loads(line))
        for rec in records:
            client = str(rec.get("client", rec.get("IP", "")))
            if tv_ip and client and client != tv_ip:
                continue
            q = rec.get("question", {})
            domain = q.get("name") if isinstance(q, dict) else str(rec.get("domain", rec.get("QH", "")))
            if not domain:
                continue
            total += 1
            reason = str(rec.get("reason", rec.get("status", ""))).lower()
            is_blocked = (not reason.startswith("notfiltered")) and (
                ("filtered" in reason) or ("blocked" in reason) or bool(rec.get("blocked"))
            )
            if _is_tracker(domain):
                if is_blocked:
                    blocked_trackers += 1
                else:
                    allowed_trackers += 1
                    top_counts[domain] = top_counts.get(domain, 0) + 1
    else:
        # Format 2: CSV (NextDNS / Pi-hole export) or plain dnsmasq / tcpdump text
        lines = raw.splitlines()
        if lines and "," in lines[0] and ("domain" in lines[0].lower() or "query" in lines[0].lower()):
            reader = csv.DictReader(lines)
            for row in reader:
                row_l = {k.lower().strip(): (v or "").strip() for k, v in row.items() if k}
                client = row_l.get("client_ip") or row_l.get("client") or row_l.get("device_ip") or ""
                if tv_ip and client and client != tv_ip:
                    continue
                domain = row_l.get("domain") or row_l.get("query") or ""
                if not domain:
                    continue
                total += 1
                status = (row_l.get("status") or row_l.get("action") or "").lower()
                is_blocked = "block" in status or "filter" in status
                if _is_tracker(domain):
                    if is_blocked:
                        blocked_trackers += 1
                    else:
                        allowed_trackers += 1
                        top_counts[domain] = top_counts.get(domain, 0) + 1
        else:
            # dnsmasq / Pi-hole log or tcpdump port 53
            for line in lines:
                if tv_ip and tv_ip not in line:
                    continue
                m = re.search(r"(?:query\[[A-Z]+\]|A\?|AAAA\?)\s+([A-Za-z0-9_.-]+\.[A-Za-z]{2,})", line)
                if not m:
                    continue
                domain = m.group(1).rstrip(".")
                total += 1
                is_blocked = "0.0.0.0" in line or "gravity" in line.lower() or "blocked" in line.lower()
                if _is_tracker(domain):
                    if is_blocked:
                        blocked_trackers += 1
                    else:
                        allowed_trackers += 1
                        top_counts[domain] = top_counts.get(domain, 0) + 1

    hours = max(window_hours, 1e-6)
    return {
        "log_path": str(log_path),
        "tv_ip": tv_ip,
        "window_hours": window_hours,
        "total_queries": total,
        "allowed_tracker_queries": allowed_trackers,
        "blocked_tracker_queries": blocked_trackers,
        "tracker_requests_per_hour": round(allowed_trackers / hours, 2),
        "top_allowed_tracker_domains": sorted(top_counts.items(), key=lambda kv: -kv[1])[:15],
    }


# ---------------------------------------------------------------------------
# Proof report generator
# ---------------------------------------------------------------------------


def _fmt_ratio(before: Optional[float], after: Optional[float], lower_is_better: bool = True) -> str:
    if before is None or after is None:
        return "N/A"
    if lower_is_better:
        if after == 0:
            return "∞ (0 remaining)" if before > 0 else "0 → 0"
        ratio = before / after
        pct = ((before - after) / before * 100.0) if before > 0 else 0.0
        return f"{ratio:.2f}x better ({pct:+.1f}%)"
    if before == 0:
        return "N/A"
    return f"{after / before:.2f}x"


def build_proof_report(
    tv_info: Dict[str, Any],
    before: Dict[str, Any],
    after: Dict[str, Any],
    apply_result: Optional[Dict[str, Any]] = None,
    undo_result: Optional[Dict[str, Any]] = None,
    kept_apps_final: Optional[List[Dict[str, Any]]] = None,
    duration_minutes: Optional[float] = None,
) -> str:
    lines = [
        f"# TV Debloat Proof Report — {tv_info.get('brand', '')} {tv_info.get('model', '')}".strip(),
        "",
        f"- **Platform:** `{tv_info.get('platform', 'unknown')}` (ADB supported: `{tv_info.get('adb_supported')}`)",
        f"- **Generated:** `{dt.datetime.now(dt.timezone.utc).isoformat()}`",
    ]
    if duration_minutes is not None:
        lines.append(f"- **Run Duration:** `{duration_minutes:.1f} min` (target: ≤15 min)")
    if tv_info.get("honest_limits"):
        lines.extend(["", f"> **Hardware/OS Wall:** {tv_info['honest_limits']}"])

    b_anim = before.get("animation_scales", {})
    a_anim = after.get("animation_scales", {})
    b_anim_s = b_anim.get("window_animation_scale") if isinstance(b_anim, dict) else None
    a_anim_s = a_anim.get("window_animation_scale") if isinstance(a_anim, dict) else None

    rows = [
        ("Cold boot to usable home (s)", before.get("cold_boot_sec"), after.get("cold_boot_sec"), "≥5x better"),
        ("Home-to-app launch avg (ms)", before.get("avg_app_launch_ms"), after.get("avg_app_launch_ms"), "≥5x better"),
        ("UI animation scale", b_anim_s, a_anim_s, "Faster / ≤0.5x"),
        ("UI frame time p95 (ms)", before.get("ui_frame_p95_ms"), after.get("ui_frame_p95_ms"), "≥5x better"),
        ("Janky frames (%)", before.get("janky_frames_pct"), after.get("janky_frames_pct"), "Lower"),
        ("Background processes (idle)", before.get("background_processes"), after.get("background_processes"), "≥50% less"),
        ("RAM in use at idle (MB)", before.get("ram_used_mb"), after.get("ram_used_mb"), "≥50% less"),
        (
            "Tracker/ad/telemetry req/hr",
            before.get("tracker_requests_per_hour"),
            after.get("tracker_requests_per_hour"),
            "100x fewer (ideally 0)",
        ),
        ("Sponsored/ad rows on home", before.get("sponsored_rows"), after.get("sponsored_rows"), "0"),
    ]

    lines.extend(
        [
            "",
            "## Before / After Metrics",
            "",
            "| Metric | Before | After | Delta | Target |",
            "|---|---|---|---|---|",
        ]
    )
    for label, b_val, a_val, target in rows:
        b_str = "Not measured" if b_val is None else str(b_val)
        a_str = "Not measured" if a_val is None else str(a_val)
        delta = _fmt_ratio(b_val, a_val) if isinstance(b_val, (int, float)) and isinstance(a_val, (int, float)) else "N/A"
        lines.append(f"| {label} | {b_str} | {a_str} | {delta} | {target} |")

    lines.extend(["", "## Full Change List", ""])
    if apply_result:
        disabled = apply_result.get("disabled_packages", [])
        lines.append(f"### Disabled Packages ({len(disabled)})")
        if disabled:
            lines.append("| Package | What it was |")
            lines.append("|---|---|")
            for p in disabled:
                lines.append(f"| `{p['package']}` | {p.get('description', '')} |")
        else:
            lines.append("_None disabled._")

        settings_ap = apply_result.get("settings_applied", [])
        lines.extend(["", f"### Settings Changed ({len(settings_ap)})"])
        if settings_ap:
            lines.append("| Table | Key | Before | After | What it does |")
            lines.append("|---|---|---|---|---|")
            for s in settings_ap:
                lines.append(
                    f"| `{s['namespace']}` | `{s['key']}` | `{s.get('previous')}` | `{s['value']}` | {s.get('description', '')} |"
                )
        else:
            lines.append("_None changed._")

        if apply_result.get("rolled_back_batches"):
            lines.extend(["", "### Auto-Rolled-Back Batches"])
            for rb in apply_result["rolled_back_batches"]:
                lines.append(
                    f"- Batch #{rb['batch_index']} ({', '.join(rb['applied'])}) was automatically rolled back because a kept app failed verification."
                )

        lines.extend(["", f"**One-command undo:** `{apply_result.get('undo_command', 'tv_debloat.py undo <snapshot_dir>')}`"])
    else:
        lines.append("_Settings/network-only run — no ADB packages modified._")

    lines.extend(["", "## Undo Verification Test", ""])
    if undo_result:
        v = undo_result.get("verification", {})
        status = "PASS — 100% exact snapshot match" if v.get("exact_match") else "FAIL — snapshot mismatch"
        lines.append(f"- **Result:** {status}")
        lines.append(f"- **Package diffs:** {len(v.get('package_diffs', []))}")
        lines.append(f"- **Settings diffs:** {len(v.get('settings_diffs', []))}")
        lines.append(f"- **Home activity matches:** `{v.get('home_matches')}`")
    else:
        lines.append("_Not run yet._")

    lines.extend(["", "## Kept Apps Playback & Launch Confirmation", ""])
    if kept_apps_final:
        lines.append("| App | Launches cleanly | Launch Time (ms) | Playback Verified |")
        lines.append("|---|---|---|---|")
        for app in kept_apps_final:
            lines.append(
                f"| `{app['package']}` | {'PASS' if app.get('ok') else 'FAIL'} | {app.get('launch_ms', 'N/A')} | {app.get('playback_verified', 'Confirm on TV')} |"
            )
    else:
        lines.append("_No kept apps recorded._")

    lines.append("")
    return "\n".join(lines)


def run_approved_pipeline(
    transport: AdbTransport,
    plan: Dict[str, Any],
    tv_info: Dict[str, Any],
    db: Dict[str, Any],
    run_dir: pathlib.Path,
    approved: bool,
    batch_size: int = 10,
    sync_wait_sec: float = 15.0,
    include_boot: bool = False,
    verify_undo_roundtrip: bool = False,
) -> Dict[str, Any]:
    """One-shot end-to-end execution after plan approval:
    measure(before) -> apply(snapshot + batches + bisection + turbo) -> optional launcher switch
    -> optional reboot & verify-reboot -> measure(after) -> report(REPORT.md).
    """
    if not approved:
        raise PermissionError("Refusing to run pipeline without explicit --approve flag.")

    t_start = time.monotonic()
    run_dir.mkdir(parents=True, exist_ok=True)
    kept_apps = list(plan.get("keep_apps", []))

    # 1. Baseline measurement
    before = measure_tv(transport, kept_apps=kept_apps, include_boot=False)
    (run_dir / "before.json").write_text(json.dumps(before, indent=2) + "\n", encoding="utf-8")

    # 2. Apply approved plan (saves full snapshot + undo.sh first)
    apply_res = apply_plan(
        transport,
        plan,
        db,
        run_dir,
        approved=True,
        batch_size=batch_size,
        sync_wait_sec=sync_wait_sec,
    )

    # 3. Optional launcher switch if a replacement launcher is requested and already installed
    launcher_res: Optional[Dict[str, Any]] = None
    l_choice = plan.get("launcher_choice", "stock_clean")
    repl_map = db.get("launcher_packages", {}).get("replacements", {})
    if l_choice in repl_map:
        repl_pkg = repl_map[l_choice]["package"]
        lcheck = launcher_check(transport, db)
        if any(r["package"] == repl_pkg for r in lcheck.get("installed_replacements", [])):
            launcher_res = launcher_switch(transport, repl_pkg, approved=True)

    # 4. Optional reboot + drift check
    reboot_res: Optional[Dict[str, Any]] = None
    if include_boot:
        after = measure_tv(transport, kept_apps=kept_apps, include_boot=True)
        reboot_res = verify_reboot(
            transport,
            apply_res,
            kept_apps=kept_apps,
            expected_home=launcher_res["requested_home"] if (launcher_res and launcher_res["verified"]) else None,
        )
        (run_dir / "verify-reboot.json").write_text(json.dumps(reboot_res, indent=2) + "\n", encoding="utf-8")
    else:
        after = measure_tv(transport, kept_apps=kept_apps, include_boot=False)
    (run_dir / "after.json").write_text(json.dumps(after, indent=2) + "\n", encoding="utf-8")

    # 5. Optional undo round-trip proof (undo -> confirm 100% parity -> re-apply & preserve custom launcher)
    undo_res: Optional[Dict[str, Any]] = None
    if verify_undo_roundtrip:
        undo_res = undo_snapshot(transport, run_dir / "snapshot", sync_wait_sec=0)
        (run_dir / "undo-verify.json").write_text(json.dumps(undo_res, indent=2) + "\n", encoding="utf-8")
        if undo_res["verification"]["exact_match"]:
            apply_plan(
                transport,
                plan,
                db,
                run_dir / "reapply",
                approved=True,
                batch_size=batch_size,
                sync_wait_sec=sync_wait_sec,
            )
            if launcher_res and launcher_res.get("verified"):
                launcher_res = launcher_switch(transport, launcher_res["requested_home"], approved=True)

    # 6. Final kept-app verification & Proof Report
    _, kept_final = verify_kept_apps(transport, kept_apps) if kept_apps else (True, [])
    duration_min = round((time.monotonic() - t_start) / 60.0, 2)
    report_md = build_proof_report(
        tv_info,
        before,
        after,
        apply_result=apply_res,
        undo_result=undo_res,
        kept_apps_final=kept_final,
        duration_minutes=duration_min,
    )
    report_path = run_dir / "REPORT.md"
    report_path.write_text(report_md, encoding="utf-8")

    return {
        "report_path": str(report_path.resolve()),
        "undo_command": apply_res["undo_command"],
        "disabled_count": len(apply_res["disabled_packages"]),
        "quarantined_count": len(apply_res.get("auto_quarantined_packages", [])),
        "launcher_switch": launcher_res,
        "verify_reboot": reboot_res,
        "undo_verified": undo_res["verification"]["exact_match"] if undo_res else None,
        "duration_minutes": duration_min,
    }


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tv_debloat.py",
        description="Safe, reversible, measured TV debloat and privacy toolkit.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_disc = sub.add_parser("discover", help="Read-only parallel LAN discovery for TVs and streaming boxes.")
    p_disc.add_argument("--no-probe", action="store_true", help="Only parse ARP + MAC OUI without TCP port probes.")
    p_disc.add_argument("--timeout", type=float, default=0.25)

    p_det = sub.add_parser("detect", help="Classify TV/box capabilities, print setup guide, and optionally probe ADB.")
    p_det.add_argument("--brand", required=True)
    p_det.add_argument("--model", required=True)
    p_det.add_argument("--os", dest="os_name", required=True)
    p_det.add_argument("--host", default=None)
    p_det.add_argument("--port", type=int, default=5555)
    p_det.add_argument("--out", type=pathlib.Path, default=None, help="Optional file or directory to save tv-info.json.")

    p_sg = sub.add_parser("setup-guide", help="Print exact remote steps to enable TV debugging or privacy settings.")
    p_sg.add_argument("--brand", required=True)
    p_sg.add_argument("--model", required=True)
    p_sg.add_argument("--os", dest="os_name", required=True)
    p_sg.add_argument("--format", choices=["md", "json"], default="md")

    p_conn = sub.add_parser("connect", help="Connect over ADB (supports auto-wait polling, Wireless pairing & macOS diagnostics).")
    p_conn.add_argument("--host", required=True)
    p_conn.add_argument("--port", type=int, default=5555)
    p_conn.add_argument("--pair-port", type=int, default=None)
    p_conn.add_argument("--pair-code", default=None)
    p_conn.add_argument("--wait", type=int, default=0, help="Auto-poll for up to N seconds until debugging is enabled & approved.")

    p_run = sub.add_parser("run", help="One-shot pipeline after approval: measure -> apply -> verify -> report.")
    p_run.add_argument("--target", required=True)
    p_run.add_argument("--plan", required=True, type=pathlib.Path)
    p_run.add_argument("--tv-info", required=True, type=pathlib.Path)
    p_run.add_argument("--out", required=True, type=pathlib.Path)
    p_run.add_argument("--approve", action="store_true")
    p_run.add_argument("--batch-size", type=int, default=10)
    p_run.add_argument("--sync-wait", type=float, default=15.0)
    p_run.add_argument("--include-boot", action="store_true")
    p_run.add_argument("--verify-undo", action="store_true")

    p_lch = sub.add_parser("launcher", help="Check SDK/HOME handlers, sideload APK safely, or switch default launcher.")
    p_lch.add_argument("action", choices=["check", "install", "switch"])
    p_lch.add_argument("--target", required=True)
    p_lch.add_argument("--apk", type=pathlib.Path, default=None)
    p_lch.add_argument("--package", dest="launcher_pkg", default=None)
    p_lch.add_argument("--approve", action="store_true")

    p_vr = sub.add_parser("verify-reboot", help="Post-reboot drift check (firmware re-enables, setupwraith, kept apps).")
    p_vr.add_argument("--target", required=True)
    p_vr.add_argument("--apply-result", required=True, type=pathlib.Path)
    p_vr.add_argument("--keep-apps", nargs="*", default=[])
    p_vr.add_argument("--expected-home", default=None)

    p_ins = sub.add_parser("inspect", help="Inspect packages over ADB and emit a plan awaiting approval.")
    p_ins.add_argument("--target", required=True, help="ADB target host:port")
    p_ins.add_argument("--keep-apps", nargs="*", default=[])
    p_ins.add_argument("--launcher", default="stock_clean", choices=["stock_clean", "flauncher", "projectivy", "cleanyourtv"])
    p_ins.add_argument("--animation", default="animation_snappy", choices=["animation_fast", "animation_snappy", "animation_instant", "unchanged"])
    p_ins.add_argument("--private-dns", default=None)
    p_ins.add_argument("--no-deep-inspect", action="store_true", help="Skip static manifest inspection on unknown packages.")
    p_ins.add_argument("--no-turbo", action="store_true", help="Disable runtime turbo (appops throttle, ART AOT, cgroup freezer).")
    p_ins.add_argument("--out", required=True, type=pathlib.Path)

    p_snap = sub.add_parser("snapshot", help="Save a complete before-snapshot and generate undo.sh.")
    p_snap.add_argument("--target", required=True)
    p_snap.add_argument("--out", required=True, type=pathlib.Path)

    p_app = sub.add_parser("apply", help="Apply an approved plan with snapshot, batching, and auto-rollback.")
    p_app.add_argument("--target", required=True)
    p_app.add_argument("--plan", required=True, type=pathlib.Path)
    p_app.add_argument("--out", required=True, type=pathlib.Path)
    p_app.add_argument("--approve", action="store_true", help="Required explicit user approval.")
    p_app.add_argument("--batch-size", type=int, default=10)
    p_app.add_argument("--sync-wait", type=float, default=15.0)
    p_app.add_argument("--replacement-home-verified", action="store_true")
    p_app.add_argument("--no-bisect", action="store_true", help="Disable O(log N) binary-search bisection on batch failure.")

    p_undo = sub.add_parser("undo", help="Restore a snapshot exactly and verify exact parity.")
    p_undo.add_argument("snapshot_dir", type=pathlib.Path)
    p_undo.add_argument("--target", required=True)
    p_undo.add_argument("--sync-wait", type=float, default=2.0)

    p_meas = sub.add_parser("measure", help="Measure TV speed, RAM, processes, frame time, and optional DNS.")
    p_meas.add_argument("--target", required=True)
    p_meas.add_argument("--keep-apps", nargs="*", default=[])
    p_meas.add_argument("--include-boot", action="store_true")
    p_meas.add_argument("--sponsored-rows", type=int, default=None)
    p_meas.add_argument("--dns-log", type=pathlib.Path, default=None)
    p_meas.add_argument("--tv-ip", default=None)
    p_meas.add_argument("--window-hours", type=float, default=1.0)
    p_meas.add_argument("--platform", default="androidtv")
    p_meas.add_argument("--out", required=True, type=pathlib.Path)

    p_dns = sub.add_parser("dns-config", help="Generate DNS blocklists and optional router DNAT rules.")
    p_dns.add_argument("--platform", required=True)
    p_dns.add_argument("--provider", default="all", choices=["adguard", "pihole", "nextdns", "all"])
    p_dns.add_argument("--router", default=None, choices=["unifi", "openwrt", "pfsense", "mikrotik", "all"])
    p_dns.add_argument("--tv-ip", default="192.168.1.50")
    p_dns.add_argument("--dns-ip", default="192.168.1.2")
    p_dns.add_argument("--out", required=True, type=pathlib.Path)

    p_mdns = sub.add_parser("measure-dns", help="Analyze DNS query log or tcpdump for tracker requests/hr.")
    p_mdns.add_argument("--log", required=True, type=pathlib.Path)
    p_mdns.add_argument("--tv-ip", default=None)
    p_mdns.add_argument("--window-hours", type=float, default=1.0)
    p_mdns.add_argument("--platform", default="androidtv")

    p_rep = sub.add_parser("report", help="Generate the before/after proof report Markdown.")
    p_rep.add_argument("--tv-info", required=True, type=pathlib.Path)
    p_rep.add_argument("--before", required=True, type=pathlib.Path)
    p_rep.add_argument("--after", required=True, type=pathlib.Path)
    p_rep.add_argument("--apply-result", type=pathlib.Path, default=None)
    p_rep.add_argument("--undo-result", type=pathlib.Path, default=None)
    p_rep.add_argument("--duration-min", type=float, default=None)
    p_rep.add_argument("--out", required=True, type=pathlib.Path)

    args = parser.parse_args(argv)
    db = load_json_ref("package-database.json")

    if args.cmd == "discover":
        res = tv_intel.discover_tvs(probe_ports=not args.no_probe, timeout=args.timeout)
        print(json.dumps({"candidates": res, "note": "Confirm ownership before connecting."}, indent=2))
        return 0

    if args.cmd == "detect":
        res = detect_tv(args.brand, args.model, args.os_name, host=args.host, port=args.port)
        if args.out is not None:
            out_path = args.out if args.out.suffix == ".json" else (args.out / "tv-info.json")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "setup-guide":
        guide = get_setup_guide(args.brand, args.model, args.os_name)
        if args.format == "json":
            print(json.dumps(guide, indent=2))
        else:
            print(format_setup_guide_markdown(guide))
        return 0

    if args.cmd == "connect":
        res = connect_tv(
            args.host,
            port=args.port,
            pair_port=args.pair_port,
            pair_code=args.pair_code,
            wait_seconds=args.wait,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["connected"] else 1

    if args.cmd == "run":
        adb = AdbTransport(args.target)
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        tv_info = json.loads(args.tv_info.read_text(encoding="utf-8"))
        try:
            res = run_approved_pipeline(
                adb,
                plan,
                tv_info,
                db,
                args.out,
                approved=args.approve,
                batch_size=args.batch_size,
                sync_wait_sec=args.sync_wait,
                include_boot=args.include_boot,
                verify_undo_roundtrip=args.verify_undo,
            )
        except PermissionError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(res, indent=2))
        if args.verify_undo and not res.get("undo_verified"):
            return 1
        return 0

    if args.cmd == "launcher":
        adb = AdbTransport(args.target)
        if args.action == "check":
            res = launcher_check(adb, db)
            print(json.dumps(res, indent=2))
            return 0
        if args.action == "install":
            if not args.apk:
                print("ERROR: --apk is required for launcher install", file=sys.stderr)
                return 2
            res = launcher_install_apk(adb, args.apk)
            print(json.dumps(res, indent=2))
            return 0 if res["installed"] else 1
        if args.action == "switch":
            if not args.launcher_pkg:
                print("ERROR: --package is required for launcher switch", file=sys.stderr)
                return 2
            try:
                res = launcher_switch(adb, args.launcher_pkg, approved=args.approve)
            except PermissionError as exc:
                print(f"ERROR: {exc}", file=sys.stderr)
                return 2
            print(json.dumps(res, indent=2))
            return 0 if res["verified"] else 1

    if args.cmd == "verify-reboot":
        adb = AdbTransport(args.target)
        app_res = json.loads(args.apply_result.read_text(encoding="utf-8"))
        res = verify_reboot(adb, app_res, kept_apps=args.keep_apps, expected_home=args.expected_home)
        print(json.dumps(res, indent=2))
        return 0 if res["kept_apps_all_ok"] else 1

    if args.cmd == "inspect":
        adb = AdbTransport(args.target)
        plan = build_plan(
            adb,
            db,
            keep_apps=args.keep_apps,
            launcher_choice=args.launcher,
            animation_profile=args.animation,
            private_dns_host=args.private_dns,
            deep_inspect=not args.no_deep_inspect,
            turbo_runtime=not args.no_turbo,
        )
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        tv_info_path = args.out / "tv-info.json"
        if not tv_info_path.exists():
            brand = adb.shell("getprop ro.product.manufacturer").stdout.strip() or "Android"
            model = adb.shell("getprop ro.product.model").stdout.strip() or "TV"
            os_hint = "Fire TV" if "amazon" in brand.lower() else "Android TV"
            tv_info = detect_tv(brand, model, os_hint, transport=adb)
            tv_info_path.write_text(json.dumps(tv_info, indent=2) + "\n", encoding="utf-8")
        md = format_plan_markdown(plan)
        (args.out / "PLAN.md").write_text(md, encoding="utf-8")
        print(md)
        return 0

    if args.cmd == "snapshot":
        adb = AdbTransport(args.target)
        snap = take_snapshot(adb, args.out)
        print(json.dumps({"snapshot_dir": str(args.out), "packages": len(snap["installed_packages"])}, indent=2))
        return 0

    if args.cmd == "apply":
        adb = AdbTransport(args.target)
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        try:
            res = apply_plan(
                adb,
                plan,
                db,
                args.out,
                approved=args.approve,
                batch_size=args.batch_size,
                sync_wait_sec=args.sync_wait,
                replacement_home_verified=args.replacement_home_verified,
                bisect_on_failure=not args.no_bisect,
            )
        except PermissionError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "undo":
        adb = AdbTransport(args.target)
        res = undo_snapshot(adb, args.snapshot_dir, sync_wait_sec=args.sync_wait)
        print(json.dumps(res, indent=2))
        return 0 if res["verification"]["exact_match"] else 1

    if args.cmd == "measure":
        adb = AdbTransport(args.target)
        dns_stats = None
        if args.dns_log:
            dns_stats = analyze_dns_log(
                args.dns_log,
                tv_ip=args.tv_ip,
                window_hours=args.window_hours,
                platform=args.platform,
            )
        res = measure_tv(
            adb,
            kept_apps=args.keep_apps,
            include_boot=args.include_boot,
            sponsored_rows=args.sponsored_rows,
            dns_stats=dns_stats,
        )
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "dns-config":
        res = generate_dns_config(
            args.platform,
            args.provider,
            args.out,
            router=args.router,
            tv_ip=args.tv_ip,
            dns_ip=args.dns_ip,
        )
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "measure-dns":
        res = analyze_dns_log(args.log, tv_ip=args.tv_ip, window_hours=args.window_hours, platform=args.platform)
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "report":
        tv_info = json.loads(args.tv_info.read_text(encoding="utf-8"))
        before = json.loads(args.before.read_text(encoding="utf-8"))
        after = json.loads(args.after.read_text(encoding="utf-8"))
        app_res = json.loads(args.apply_result.read_text(encoding="utf-8")) if args.apply_result else None
        undo_res = json.loads(args.undo_result.read_text(encoding="utf-8")) if args.undo_result else None
        md = build_proof_report(
            tv_info,
            before,
            after,
            apply_result=app_res,
            undo_result=undo_res,
            duration_minutes=args.duration_min,
        )
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
        print(md)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
