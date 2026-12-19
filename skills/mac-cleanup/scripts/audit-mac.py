#!/usr/bin/env python3
"""Read-only Mac cleanup & health audit.

Never reads ~/Documents/Credentials, .env*, .pem, .key, .ssh, .gnupg, or shell/auth files.
Never deletes or modifies anything on disk.
"""
import argparse
import collections
import glob
import json
import os
import plistlib
import re
import shutil
import subprocess
import tempfile

HOME = os.path.expanduser("~")
PROJECTS = os.path.join(HOME, "src")
PRUNE_DIRS = {"Credentials", ".ssh", ".gnupg", ".private_keys", ".Trash"}
CLI_BINS = ("grok", "node", "pnpm", "uv", "python3", "git", "brew", "ci", "mecca")
UDID_RE = re.compile(r"^([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})")

SCOPE_SECTIONS = {
    "all": ("disk", "home", "projects", "tmpdir", "caches", "snapshots", "sim_pool", "launchagents", "cli_bins", "symlinks"),
    "projects": ("projects", "symlinks"),
    "home": ("home", "caches", "symlinks"),
    "mac": ("disk", "tmpdir", "caches", "snapshots", "sim_pool"),
    "organize": ("home",),
    "verify": ("disk", "projects", "sim_pool", "launchagents", "cli_bins", "symlinks"),
}


def sh(cmd, cwd=None, timeout=15):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"command not found: {cmd[0]}"
    except PermissionError:
        return 126, "", f"permission denied: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout}s: {' '.join(cmd)}"


def safe_listdir(path):
    try:
        return os.listdir(path)
    except (FileNotFoundError, PermissionError, OSError):
        return []


def scan_broken_symlinks(roots):
    """Scan (base, max_depth) pairs for broken symlinks without ever entering PRUNE_DIRS."""
    broken = []
    for base, maxd in roots:
        if not os.path.exists(base):
            continue
        for dp, dns, fns in os.walk(base, onerror=lambda _e: None):
            depth = 0 if dp == base else os.path.relpath(dp, base).count(os.sep) + 1
            # Prune sensitive directories before checking or descending.
            allowed_dns = [d for d in dns if d not in PRUNE_DIRS]
            for entry in allowed_dns + fns:
                p = os.path.join(dp, entry)
                if os.path.islink(p) and not os.path.exists(p):
                    try:
                        target = os.readlink(p)
                    except OSError:
                        target = "<unreadable>"
                    broken.append({"path": p, "target": target})
            if depth >= maxd:
                dns[:] = []
            else:
                dns[:] = allowed_dns
    return broken


def audit_disk(home=HOME):
    _, df_out, _ = sh(["df", "-h", "/", "/Volumes/DevCache"])
    root_avail = None
    for line in df_out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 4 and parts[-1] == "/":
            root_avail = parts[3]
            break
    sp = os.path.join(home, ".local/share/devcache.sparseimage")
    sp_size = None
    open_handles = None
    if os.path.exists(sp):
        _, sz, _ = sh(["du", "-sh", sp])
        sp_size = sz.split()[0] if sz else None
        _, locks, _ = sh(["lsof", "+f", "--", "/Volumes/DevCache"])
        open_handles = max(0, len(locks.splitlines()) - 1) if locks else 0
    return {
        "df": df_out,
        "root_avail": root_avail,
        "devcache_sparseimage_size": sp_size,
        "devcache_open_handles": open_handles,
    }


def audit_home(home=HOME):
    home_entries = safe_listdir(home)
    vis = [e for e in home_entries if not e.startswith(".")]
    hid = [e for e in home_entries if e.startswith(".")]
    desk = [e for e in safe_listdir(os.path.join(home, "Desktop")) if not e.startswith(".")]
    dl = [e for e in safe_listdir(os.path.join(home, "Downloads")) if not e.startswith(".")]
    docs = [e for e in safe_listdir(os.path.join(home, "Documents")) if not e.startswith(".")]
    keep_dots = {
        ".ssh", ".gnupg", ".private_keys", ".Trash", ".config", ".local", ".cache",
        ".agents", ".claude", ".codex", ".cursor", ".gemini", ".t3", ".antigravity",
        ".git", ".npm", ".pnpm-store", ".cargo", ".rustup", ".nvm", ".bun", ".swiftpm",
        ".grok", ".copilot",
    }
    phantoms = []
    for e in sorted(hid):
        if e in keep_dots:
            continue
        p = os.path.join(home, e)
        if os.path.isdir(p) and not os.path.islink(p):
            sub = safe_listdir(p)
            if len(sub) == 0 or sub == ["skills"] or sub == [".DS_Store"]:
                phantoms.append(e)
    return {
        "visible_count": len(vis),
        "hidden_count": len(hid),
        "desktop_count": len(desk),
        "downloads_count": len(dl),
        "documents_top_level": sorted(docs),
        "phantom_dotfolders": phantoms,
    }


def audit_projects(projects=PROJECTS):
    worktrees = {}
    wt_total = 0
    if os.path.isdir(projects):
        for e in sorted(safe_listdir(projects)):
            p = os.path.join(projects, e)
            if os.path.isdir(os.path.join(p, ".git")):
                rc, wout, _ = sh(["git", "-C", p, "worktree", "list"])
                if rc == 0:
                    lines = wout.splitlines()
                    if len(lines) > 1:
                        cnt = len(lines) - 1
                        worktrees[e] = cnt
                        wt_total += cnt
    return {"linked_worktrees": worktrees, "linked_worktrees_total": wt_total}


def audit_tmpdir():
    tmp = os.environ.get("TMPDIR", "/tmp").rstrip("/")
    entries = safe_listdir(tmp) if os.path.isdir(tmp) else []
    top_prefixes = []
    if len(entries) > 200:
        c = collections.Counter(x.split("-")[0].split("_")[0][:20] for x in entries)
        top_prefixes = c.most_common(8)
    return {"path": tmp, "entry_count": len(entries), "top_prefixes": top_prefixes}


def audit_caches(home=HOME):
    check_paths = [
        os.path.join(home, "Library/Developer/MobileBuildMCP"),
        os.path.join(home, "Library/Developer/CoreSimulator"),
        os.path.join(home, "Library/Developer/Xcode/iOS DeviceSupport"),
        os.path.join(home, "Library/pnpm"),
        os.path.join(home, "Library/Caches/ms-playwright"),
        os.path.join(home, ".claude/projects"),
        os.path.join(home, ".codex/sessions"),
        os.path.join(home, ".grok/sessions"),
        os.path.join(home, ".t3"),
        os.path.join(home, ".cache"),
        "/opt/homebrew/share/android-commandlinetools",
    ]
    existing = [p for p in check_paths if os.path.exists(p)]
    sizes = {}
    if existing:
        _, dout, _ = sh(["du", "-shx"] + existing, timeout=30)
        for line in dout.splitlines():
            parts = line.split("\t", 1)
            if len(parts) == 2:
                sizes[parts[1]] = parts[0]
    _, pstore, _ = sh(["pnpm", "store", "path"])
    return {"sizes": sizes, "pnpm_store_path": pstore or None}


def audit_snapshots():
    rc, out, err = sh(["tmutil", "listlocalsnapshots", "/"])
    if rc != 0:
        return {"count": None, "snapshots": [], "error": err or f"rc={rc}"}
    snaps = [line.strip() for line in out.splitlines() if line.strip().startswith("com.apple.")]
    return {"count": len(snaps), "snapshots": snaps}


def find_sim_pool_file(home=HOME):
    candidates = [
        os.path.join(home, ".agents/skills/sim-pool/pool.txt"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "../../sim-pool/pool.txt")),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def audit_sim_pool(home=HOME):
    pool_path = find_sim_pool_file(home)
    if not pool_path:
        return {"pool_file": None, "configured": [], "stale": [], "error": "pool.txt not found"}
    configured = []
    try:
        with open(pool_path, encoding="utf-8") as fh:
            for line in fh:
                m = UDID_RE.match(line.strip())
                if m:
                    configured.append(m.group(1))
    except OSError as exc:
        return {"pool_file": pool_path, "configured": [], "stale": [], "error": str(exc)}
    rc, out, err = sh(["xcrun", "simctl", "list", "devices", "-j"])
    if rc != 0:
        return {"pool_file": pool_path, "configured": configured, "stale": [], "error": err or f"rc={rc}"}
    try:
        data = json.loads(out)
    except ValueError as exc:
        return {"pool_file": pool_path, "configured": configured, "stale": [], "error": str(exc)}
    available = {
        d["udid"]
        for devs in data.get("devices", {}).values()
        for d in devs
        if d.get("isAvailable", True) and "udid" in d
    }
    stale = [u for u in configured if u not in available]
    return {"pool_file": pool_path, "configured": configured, "stale": stale}


def audit_launchagents(home=HOME):
    plists = sorted(glob.glob(os.path.join(home, "Library/LaunchAgents/*.plist")))
    issues = []
    for pl in plists:
        name = os.path.basename(pl)
        try:
            with open(pl, "rb") as f:
                data = plistlib.load(f)
        except Exception as exc:
            issues.append({"plist": name, "error": str(exc)})
            continue
        paths = []
        if isinstance(data.get("Program"), str):
            paths.append(data["Program"])
        args = data.get("ProgramArguments", [])
        if isinstance(args, list) and args:
            paths.append(args[0])
            for a in args[1:]:
                if isinstance(a, str) and (a.startswith(home) or a.startswith("/opt/")):
                    paths.append(a)
        if isinstance(data.get("WorkingDirectory"), str):
            paths.append(data["WorkingDirectory"])
        watch_paths = data.get("WatchPaths", [])
        if isinstance(watch_paths, list):
            for wp in watch_paths:
                if isinstance(wp, str):
                    paths.append(wp)
        missing = [p for p in paths if not os.path.exists(p)]
        if missing:
            issues.append({"plist": name, "missing": missing})
    return {"checked": len(plists), "issues": issues, "issue_count": len(issues)}


def audit_cli_bins():
    resolved = {}
    missing = []
    for name in CLI_BINS:
        path = shutil.which(name)
        if path and os.path.exists(path):
            resolved[name] = path
        else:
            missing.append(name)
    return {"resolved": resolved, "missing": missing}


def audit_symlinks(home=HOME, projects=PROJECTS, scope="all"):
    if scope == "projects":
        roots = [(projects, 2)]
    else:
        roots = [
            (home, 1),
            (projects, 2),
            (os.path.join(home, ".agents/skills"), 1),
            (os.path.join(home, ".claude/skills"), 1),
            (os.path.join(home, ".copilot/skills"), 1),
            (os.path.join(home, ".grok"), 2),
            (os.path.join(home, ".swiftpm"), 1),
        ]
    broken = scan_broken_symlinks(roots)
    return {"count": len(broken), "broken": broken}


def run_audit(scope="all", home=HOME, projects=PROJECTS):
    sections = SCOPE_SECTIONS[scope]
    report = {"scope": scope}
    if "disk" in sections:
        report["disk"] = audit_disk(home)
    if "home" in sections:
        report["home"] = audit_home(home)
    if "projects" in sections:
        report["projects"] = audit_projects(projects)
    if "tmpdir" in sections:
        report["tmpdir"] = audit_tmpdir()
    if "caches" in sections:
        report["caches"] = audit_caches(home)
    if "snapshots" in sections:
        report["snapshots"] = audit_snapshots()
    if "sim_pool" in sections:
        report["sim_pool"] = audit_sim_pool(home)
    if "launchagents" in sections:
        report["launchagents"] = audit_launchagents(home)
    if "cli_bins" in sections:
        report["cli_bins"] = audit_cli_bins()
    if "symlinks" in sections:
        report["symlinks"] = audit_symlinks(home, projects, scope)
    return report


def compute_diff(before, after):
    metrics = [
        ("disk.root_avail", lambda r: r.get("disk", {}).get("root_avail")),
        ("home.visible_count", lambda r: r.get("home", {}).get("visible_count")),
        ("home.desktop_count", lambda r: r.get("home", {}).get("desktop_count")),
        ("home.downloads_count", lambda r: r.get("home", {}).get("downloads_count")),
        ("home.phantom_dotfolders", lambda r: len(r["home"]["phantom_dotfolders"]) if "home" in r else None),
        ("projects.linked_worktrees_total", lambda r: r.get("projects", {}).get("linked_worktrees_total")),
        ("tmpdir.entry_count", lambda r: r.get("tmpdir", {}).get("entry_count")),
        ("snapshots.count", lambda r: r.get("snapshots", {}).get("count")),
        ("sim_pool.stale_count", lambda r: len(r["sim_pool"]["stale"]) if "sim_pool" in r else None),
        ("launchagents.issue_count", lambda r: r.get("launchagents", {}).get("issue_count")),
        ("cli_bins.missing_count", lambda r: len(r["cli_bins"]["missing"]) if "cli_bins" in r else None),
        ("symlinks.count", lambda r: r.get("symlinks", {}).get("count")),
    ]
    deltas = {}
    for key, getter in metrics:
        b = getter(before)
        a = getter(after)
        if b is None and a is None:
            continue
        entry = {"before": b, "after": a}
        if isinstance(b, (int, float)) and isinstance(a, (int, float)):
            entry["delta"] = a - b
        if b != a:
            deltas[key] = entry
    return deltas


def print_text_report(report, diff=None):
    def section(title):
        print(f"\n=== {title} ===")

    if "disk" in report:
        section("1. DISK & VOLUMES")
        d = report["disk"]
        print(d["df"])
        if d["devcache_sparseimage_size"]:
            print(f"DevCache sparseimage: {d['devcache_sparseimage_size']}")
            print(f"DevCache open handles: {d['devcache_open_handles']}")

    if "home" in report:
        section("2. HOME & ZERO-CLUTTER COUNTS")
        h = report["home"]
        print(
            f"~ visible: {h['visible_count']} | ~ hidden: {h['hidden_count']} | "
            f"Desktop: {h['desktop_count']} | Downloads: {h['downloads_count']}"
        )
        print(f"Phantom/skills-only dotfolders: {len(h['phantom_dotfolders'])} {h['phantom_dotfolders'][:10]}")

    if "projects" in report:
        section("3. PROJECTS WORKTREES")
        pr = report["projects"]
        for repo, cnt in pr["linked_worktrees"].items():
            print(f"  {repo}: {cnt} linked worktree(s)")
        print(f"Total linked worktrees: {pr['linked_worktrees_total']}")

    if "tmpdir" in report:
        section("4. MACOS $TMPDIR LEAK CHECK")
        t = report["tmpdir"]
        print(f"{t['path']}: {t['entry_count']} entries")
        if t["top_prefixes"]:
            print("Top prefixes:", t["top_prefixes"])

    if "caches" in report:
        section("5. DEVELOPER & PACKAGE CACHES")
        c = report["caches"]
        for path, sz in c["sizes"].items():
            print(f"  {sz}\t{path}")
        if c["pnpm_store_path"]:
            print(f"  Active pnpm store: {c['pnpm_store_path']}")

    if "snapshots" in report:
        section("6. APFS LOCAL SNAPSHOTS")
        sn = report["snapshots"]
        if sn.get("error"):
            print(f"  Unavailable: {sn['error']}")
        else:
            print(f"Local snapshots: {sn['count']}")
            for s in sn["snapshots"][:10]:
                print(f"  {s}")

    if "sim_pool" in report:
        section("7. SIM-POOL UDID CHECK")
        sp = report["sim_pool"]
        if sp.get("error"):
            print(f"  WARN: {sp['error']}")
        elif sp["stale"]:
            print(f"  WARN stale UDIDs in {sp['pool_file']}: {sp['stale']}")
        else:
            print(f"  OK ({len(sp['configured'])} configured UDIDs verified)")

    if "launchagents" in report:
        section("8. LAUNCHAGENT WIRING")
        la = report["launchagents"]
        for iss in la["issues"]:
            if "error" in iss:
                print(f"  ERR  {iss['plist']}: {iss['error']}")
            else:
                print(f"  WARN {iss['plist']}: missing {iss['missing']}")
        print(f"Checked {la['checked']} LaunchAgents, issues: {la['issue_count']}")

    if "cli_bins" in report:
        section("9. CLI BINARIES")
        cb = report["cli_bins"]
        print(f"Resolved: {len(cb['resolved'])}/{len(CLI_BINS)} | Missing: {cb['missing']}")

    if "symlinks" in report:
        section("10. BROKEN SYMLINKS")
        sy = report["symlinks"]
        print(f"Broken symlinks: {sy['count']}")
        for item in sy["broken"][:15]:
            print(f"  {item['path']} -> {item['target']}")

    if diff is not None:
        section("DIFF VS BEFORE")
        if not diff:
            print("  No metric changes.")
        else:
            for key, entry in diff.items():
                delta = f" ({entry['delta']:+})" if "delta" in entry else ""
                print(f"  {key}: {entry['before']} -> {entry['after']}{delta}")


def run_selftest():
    with tempfile.TemporaryDirectory() as tmp:
        # 1. Verify Credentials is strictly excluded at maxd=1 AND maxd=5.
        docs = os.path.join(tmp, "Documents")
        creds = os.path.join(docs, "Credentials")
        os.makedirs(creds)
        os.symlink("/nonexistent/top-level", os.path.join(tmp, "broken-top"))
        os.symlink("/nonexistent/in-docs", os.path.join(docs, "broken-docs"))
        os.symlink("/nonexistent/in-creds", os.path.join(creds, "broken-cred"))

        found_d1 = scan_broken_symlinks([(tmp, 1)])
        paths_d1 = [x["path"] for x in found_d1]
        assert os.path.join(tmp, "broken-top") in paths_d1, f"expected depth-0 broken symlink, got {paths_d1}"
        assert os.path.join(docs, "broken-docs") in paths_d1, f"expected depth-1 broken symlink, got {paths_d1}"
        assert not any("Credentials" in p for p in paths_d1), f"Credentials leaked at maxd=1: {paths_d1}"

        found_d5 = scan_broken_symlinks([(tmp, 5)])
        paths_d5 = [x["path"] for x in found_d5]
        assert not any("Credentials" in p for p in paths_d5), f"Credentials leaked at maxd=5: {paths_d5}"

        # 2. Verify JSON serialization and --diff computation.
        before = {
            "scope": "home",
            "home": {"visible_count": 10, "desktop_count": 3, "downloads_count": 5, "phantom_dotfolders": [".a", ".b"]},
            "symlinks": {"count": 2, "broken": []},
        }
        after = {
            "scope": "home",
            "home": {"visible_count": 10, "desktop_count": 0, "downloads_count": 0, "phantom_dotfolders": []},
            "symlinks": {"count": 0, "broken": []},
        }
        encoded = json.dumps(after)
        assert json.loads(encoded)["home"]["desktop_count"] == 0
        delta = compute_diff(before, after)
        assert delta["home.desktop_count"]["delta"] == -3, delta
        assert delta["home.downloads_count"]["delta"] == -5, delta
        assert delta["home.phantom_dotfolders"]["delta"] == -2, delta
        assert delta["symlinks.count"]["delta"] == -2, delta
        assert "home.visible_count" not in delta, delta

    print("audit-mac.py selftest: PASS")


def main():
    parser = argparse.ArgumentParser(description="Read-only Mac cleanup & health audit.")
    parser.add_argument("--scope", choices=sorted(SCOPE_SECTIONS.keys()), default="all")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    parser.add_argument("--diff", metavar="BEFORE_JSON", help="Compare against a prior --json report")
    parser.add_argument("--selftest", action="store_true", help="Run internal self-tests and exit")
    args = parser.parse_args()

    if args.selftest:
        run_selftest()
        return

    report = run_audit(scope=args.scope)
    diff = None
    if args.diff:
        with open(args.diff, encoding="utf-8") as fh:
            before = json.load(fh)
        diff = compute_diff(before, report)

    if args.as_json:
        if diff is not None:
            report["diff"] = diff
        print(json.dumps(report, indent=2))
    else:
        print_text_report(report, diff=diff)


if __name__ == "__main__":
    main()
