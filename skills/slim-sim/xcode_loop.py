#!/usr/bin/env python3
"""Timed build -> install -> tap -> screenshot loop through Apple's Xcode MCP (xcrun mcpbridge).

  xcode_loop.py <project.xcodeproj|.xcworkspace> <destination displayTitle> <device udid> \
                <out_dir> [tap "x y"] [-- launch args...]

Xcode must be open and this agent approved once (XcodeOpenWorkspace triggers the prompt).
"""
import base64, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xcode_mcp import Bridge

argv = sys.argv[1:]
launch = argv[argv.index("--") + 1:] if "--" in argv else []
argv = argv[:argv.index("--")] if "--" in argv else argv
project, dest, udid, out = argv[:4]
tap = argv[4] if len(argv) > 4 else None
os.makedirs(out, exist_ok=True)

def text(r): return "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
def save_images(r, tag):
    paths = []
    for i, c in enumerate(c for c in r.get("content", []) if c.get("type") == "image"):
        p = os.path.join(out, f"{tag}-{i}.{c.get('mimeType','image/png').split('/')[-1]}")
        open(p, "wb").write(base64.b64decode(c["data"])); paths.append(p)
    # Some builds return file paths instead of inline images.
    try: sp = json.loads(text(r)).get("screenshotPath")
    except ValueError: sp = None
    if sp and os.path.exists(sp):
        import shutil; d = os.path.join(out, f"{tag}.png"); shutil.copy(sp, d); paths.append(d)
    return paths

T, t0, b = {}, time.time(), Bridge()
def step(name, tool, args):
    s = time.time(); r = b.call(tool, args); T[name] = round(time.time() - s, 1)
    if r.get("isError"): sys.exit(f"{name} failed: {text(r)[:2000]}")
    return r

ws = step("open", "XcodeOpenWorkspace", {"path": project})["structuredContent"]["workspaceIdentifier"]
step("destination", "XcodeSwitchRunDestination", {"workspaceIdentifier": ws, "displayTitle": dest})
r = step("session", "DeviceInteractionStartWorkspaceSession",
         {"workspaceIdentifier": ws, "deviceIdentifier": udid, "sessionIdentifier": f"Slim Sim Loop {int(t0)}"})
sc = r.get("structuredContent") or {}
key = sc.get("interactionSessionKey") or sc.get("sessionKey") or sc.get("sessionIdentifier") or f"Slim Sim Loop {int(t0)}"
run_args = {"workspaceIdentifier": ws, "interactionSessionKey": key}
if launch: run_args["commandLineArguments"] = launch
step("build_install_run", "DeviceInteractionInstallAndRun", run_args)
# InstallAndRun returns while the app is still launching behind SpringBoard; taps sent then are lost.
for _ in range(20):
    before = step("capture_before", "DeviceInteractionSynthesize", {"interactSessionKey": key, "interactionCommand": "w 0.5"})
    try:
        if json.loads(text(before)).get("applicationState") == "Running": break
    except ValueError: break
if tap:
    step("tap", "DeviceInteractionSynthesize", {"interactSessionKey": key, "interactionCommand": f"t {tap}"})
    time.sleep(1)
after = step("screenshot", "DeviceInteractionSynthesize", {"interactSessionKey": key, "interactionCommand": ""})
b.call("DeviceInteractionEndSession", {"interactSessionKey": key, "interactionSessionKey": key})
T["total"] = round(time.time() - t0, 1)
print(json.dumps({"timings_s": T, "before": save_images(before, "before"), "after": save_images(after, "after"),
                  "hierarchy_after": text(after)[:1500]}, indent=1))
