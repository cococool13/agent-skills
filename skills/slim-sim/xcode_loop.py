#!/usr/bin/env python3
"""Timed build -> install -> tap -> screenshot loop through Apple's Xcode MCP (xcrun mcpbridge).

  xcode_loop.py <project.xcodeproj|.xcworkspace> <destination displayTitle> <device udid> \
                <out_dir> [tap "x y"] [-- launch args...]

Xcode must be open and this agent approved once (XcodeOpenWorkspace triggers the prompt).
"""
import base64
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xcode_mcp import Bridge


def parse_args(raw_argv):
    if "--" in raw_argv:
        idx = raw_argv.index("--")
        argv, launch = raw_argv[:idx], raw_argv[idx + 1:]
    else:
        argv, launch = raw_argv, []
    if len(argv) < 4 or len(argv) > 5:
        sys.exit(__doc__.strip())
    project, dest, udid, out = argv[:4]
    tap = argv[4] if len(argv) == 5 else None
    if tap is not None:
        parts = tap.split()
        if len(parts) != 2:
            sys.exit(f"Invalid tap coordinates (expected 'x y'): {tap!r}")
        try:
            float(parts[0])
            float(parts[1])
        except ValueError:
            sys.exit(f"Invalid numeric tap coordinates (expected 'x y'): {tap!r}")
    return project, dest, udid, out, tap, launch


def text(r):
    return "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")


def save_images(r, out, tag):
    paths = []
    for i, c in enumerate(c for c in r.get("content", []) if c.get("type") == "image"):
        ext = c.get("mimeType", "image/png").split("/")[-1]
        p = os.path.join(out, f"{tag}-{i}.{ext}")
        with open(p, "wb") as fh:
            fh.write(base64.b64decode(c["data"]))
        paths.append(p)
    # Some builds return file paths instead of inline images.
    try:
        sp = json.loads(text(r)).get("screenshotPath")
    except ValueError:
        sp = None
    if sp and os.path.exists(sp):
        d = os.path.join(out, f"{tag}.png")
        shutil.copy(sp, d)
        paths.append(d)
    return paths


def main():
    project, dest, udid, out, tap, launch = parse_args(sys.argv[1:])
    os.makedirs(out, exist_ok=True)

    timings, t0 = {}, time.time()
    key = None
    b = Bridge()

    def step(name, tool, args):
        s = time.time()
        r = b.call(tool, args)
        timings[name] = round(time.time() - s, 1)
        if r.get("isError"):
            sys.exit(f"{name} failed: {text(r)[:2000]}")
        return r

    try:
        ws = step("open", "XcodeOpenWorkspace", {"path": project})["structuredContent"]["workspaceIdentifier"]
        step("destination", "XcodeSwitchRunDestination", {"workspaceIdentifier": ws, "displayTitle": dest})
        r = step(
            "session",
            "DeviceInteractionStartWorkspaceSession",
            {"workspaceIdentifier": ws, "deviceIdentifier": udid, "sessionIdentifier": f"Slim Sim Loop {int(t0)}"},
        )
        sc = r.get("structuredContent") or {}
        key = sc.get("interactionSessionKey") or sc.get("sessionKey") or sc.get("sessionIdentifier") or f"Slim Sim Loop {int(t0)}"
        run_args = {"workspaceIdentifier": ws, "interactionSessionKey": key}
        if launch:
            run_args["commandLineArguments"] = launch
        step("build_install_run", "DeviceInteractionInstallAndRun", run_args)

        # InstallAndRun returns while the app is still launching behind SpringBoard; wait for Running.
        before = None
        last_state = None
        running = False
        wait_t0 = time.time()
        for _ in range(20):
            before = step(
                "capture_before",
                "DeviceInteractionSynthesize",
                {"interactSessionKey": key, "interactionCommand": "w 0.5"},
            )
            try:
                data = json.loads(text(before))
                last_state = data.get("applicationState") if isinstance(data, dict) else None
            except ValueError:
                last_state = None
            if last_state == "Running":
                running = True
                break
        timings["capture_before"] = round(time.time() - wait_t0, 1)
        if not running:
            sys.exit(f"App never reached applicationState='Running' after 20 polls (last state: {last_state!r}); refusing to tap SpringBoard.")

        if tap:
            step("tap", "DeviceInteractionSynthesize", {"interactSessionKey": key, "interactionCommand": f"t {tap}"})
            time.sleep(1)
        after = step("screenshot", "DeviceInteractionSynthesize", {"interactSessionKey": key, "interactionCommand": ""})
        timings["total"] = round(time.time() - t0, 1)
        print(
            json.dumps(
                {
                    "timings_s": timings,
                    "before": save_images(before, out, "before"),
                    "after": save_images(after, out, "after"),
                    "hierarchy_after": text(after)[:1500],
                },
                indent=1,
            )
        )
    finally:
        if key is not None:
            try:
                b.call("DeviceInteractionEndSession", {"interactSessionKey": key, "interactionSessionKey": key})
            except Exception as exc:
                print(f"warning: DeviceInteractionEndSession failed: {exc}", file=sys.stderr)
        b.close()


if __name__ == "__main__":
    main()
