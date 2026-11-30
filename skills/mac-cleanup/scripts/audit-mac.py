#!/usr/bin/env python3
"""Read-only Mac cleanup & health audit for /Users/cococool.

Never reads ~/Documents/Credentials, .env*, .pem, .key, or shell/auth files.
Never deletes or modifies anything on disk.
"""
import collections
import glob
import os
import plistlib
import subprocess

HOME = os.path.expanduser("~")
PROJECTS = os.path.join(HOME, "Projects")


def sh(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def section(title):
    print(f"\n=== {title} ===")


def main():
    section("1. DISK & VOLUMES")
    _, out, _ = sh(["df", "-h", "/", "/Volumes/DevCache"])
    print(out)
    sp = os.path.join(HOME, ".local/share/devcache.sparseimage")
    if os.path.exists(sp):
        _, sz, _ = sh(["du", "-sh", sp])
        print(f"DevCache sparseimage: {sz}")
        _, locks, _ = sh(["lsof", "+f", "--", "/Volumes/DevCache"])
        lock_lines = locks.splitlines()
        print(f"DevCache open handles: {max(0, len(lock_lines) - 1)}")

    section("2. HOME & ZERO-CLUTTER COUNTS")
    vis = [e for e in os.listdir(HOME) if not e.startswith(".")]
    hid = [e for e in os.listdir(HOME) if e.startswith(".")]
    desk = [e for e in os.listdir(os.path.join(HOME, "Desktop")) if not e.startswith(".")]
    dl = [e for e in os.listdir(os.path.join(HOME, "Downloads")) if not e.startswith(".")]
    print(f"~ visible: {len(vis)} | ~ hidden: {len(hid)} | Desktop: {len(desk)} | Downloads: {len(dl)}")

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
        p = os.path.join(HOME, e)
        if os.path.isdir(p) and not os.path.islink(p):
            try:
                sub = os.listdir(p)
            except OSError:
                continue
            if len(sub) == 0 or sub == ["skills"] or sub == [".DS_Store"]:
                phantoms.append(e)
    print(f"Phantom/skills-only dotfolders: {len(phantoms)} {phantoms[:10]}")

    section("3. PROJECTS WORKTREES")
    wt_total = 0
    if os.path.isdir(PROJECTS):
        for e in sorted(os.listdir(PROJECTS)):
            p = os.path.join(PROJECTS, e)
            if os.path.isdir(os.path.join(p, ".git")):
                _, wout, _ = sh(["git", "-C", p, "worktree", "list"])
                lines = wout.splitlines()
                if len(lines) > 1:
                    wt_total += len(lines) - 1
                    print(f"  {e}: {len(lines) - 1} linked worktree(s)")
    print(f"Total linked worktrees: {wt_total}")

    section("4. MACOS $TMPDIR LEAK CHECK")
    tmp = os.environ.get("TMPDIR", "/tmp").rstrip("/")
    if os.path.isdir(tmp):
        entries = os.listdir(tmp)
        print(f"{tmp}: {len(entries)} entries")
        if len(entries) > 200:
            c = collections.Counter(x.split("-")[0].split("_")[0][:20] for x in entries)
            print("Top prefixes:", c.most_common(8))

    section("5. DEVELOPER & PACKAGE CACHES")
    check_paths = [
        os.path.join(HOME, "Library/Developer/MobileBuildMCP"),
        os.path.join(HOME, "Library/Developer/CoreSimulator"),
        os.path.join(HOME, "Library/Developer/Xcode/iOS DeviceSupport"),
        os.path.join(HOME, "Library/pnpm"),
        os.path.join(HOME, "Library/Caches/ms-playwright"),
        os.path.join(HOME, ".claude/projects"),
        os.path.join(HOME, ".codex/sessions"),
        os.path.join(HOME, ".grok/sessions"),
        os.path.join(HOME, ".t3"),
        os.path.join(HOME, ".cache"),
        "/opt/homebrew/share/android-commandlinetools",
    ]
    existing = [p for p in check_paths if os.path.exists(p)]
    if existing:
        _, dout, _ = sh(["du", "-shx"] + existing)
        for line in dout.splitlines():
            print(" ", line)
    _, pstore, _ = sh(["pnpm", "store", "path"])
    if pstore:
        print(f"  Active pnpm store: {pstore}")

    section("6. LAUNCHAGENT WIRING")
    plists = sorted(glob.glob(os.path.join(HOME, "Library/LaunchAgents/*.plist")))
    bad_agents = 0
    for pl in plists:
        try:
            with open(pl, "rb") as f:
                data = plistlib.load(f)
        except Exception as e:
            print(f"  ERR  {os.path.basename(pl)}: {e}")
            bad_agents += 1
            continue
        paths = []
        args = data.get("ProgramArguments", [])
        if args:
            paths.append(args[0])
            for a in args[1:]:
                if a.startswith(HOME) or a.startswith("/opt/"):
                    paths.append(a)
        if data.get("WorkingDirectory"):
            paths.append(data["WorkingDirectory"])
        missing = [p for p in paths if not os.path.exists(p)]
        if missing:
            print(f"  WARN {os.path.basename(pl)}: missing {missing}")
            bad_agents += 1
    print(f"Checked {len(plists)} LaunchAgents, issues: {bad_agents}")

    section("7. BROKEN SYMLINKS")
    broken = []
    for base, maxd in [
        (HOME, 1),
        (os.path.join(HOME, ".agents/skills"), 1),
        (os.path.join(HOME, ".claude/skills"), 1),
        (os.path.join(HOME, ".copilot/skills"), 1),
        (os.path.join(HOME, ".grok"), 2),
        (os.path.join(HOME, ".swiftpm"), 1),
    ]:
        if not os.path.exists(base):
            continue
        for dp, dns, fns in os.walk(base):
            depth = os.path.relpath(dp, base).count(os.sep) if dp != base else 0
            if depth >= maxd:
                dns[:] = []
            for entry in dns + fns:
                p = os.path.join(dp, entry)
                if os.path.islink(p) and not os.path.exists(p):
                    broken.append((p, os.readlink(p)))
    print(f"Broken symlinks: {len(broken)}")
    for b, t in broken[:15]:
        print(f"  {b} -> {t}")


if __name__ == "__main__":
    main()
