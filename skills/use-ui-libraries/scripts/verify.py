"""Prove catalog entries in throwaway projects and record the result in verified.json.

  verify.py                    recheck the whole catalog
  verify.py vaul @magicui      recheck entries whose key or title contains a term
  verify.py --failed           recheck only what failed last time
  verify.py --try @magicui/dock   prove one registry item or npm package, save nothing

Package install scripts never run, and installs get a clean HOME and environment.
"""

import argparse
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import find

STYLE = "radix-nova"  # What `shadcn init` writes for Radix projects.
# Supplied by the host app, so they do not count toward a package's size.
HOST = [
    "react",
    "react-dom",
    "react-native",
    "react-native-web",
    "react-native-reanimated",
    "react-native-gesture-handler",
    "react-native-worklets",
    "@shopify/react-native-skia",
    "expo",
    "expo-haptics",
    "next",
    "vue",
    "svelte",
    "solid-js",
    "@angular/core",
    "@angular/common",
]
ASSETS = [
    "woff",
    "woff2",
    "ttf",
    "otf",
    "png",
    "jpg",
    "svg",
    "gif",
    "wasm",
    "mp3",
    "mp4",
    "glsl",
]
COMPONENTS = {
    "$schema": "https://ui.shadcn.com/schema.json",
    "style": STYLE,
    "rsc": True,
    "tsx": True,
    "tailwind": {
        "config": "",
        "css": "app/globals.css",
        "baseColor": "neutral",
        "cssVariables": True,
    },
    "aliases": {
        "components": "@/components",
        "utils": "@/lib/utils",
        "ui": "@/components/ui",
        "lib": "@/lib",
        "hooks": "@/hooks",
    },
    "iconLibrary": "lucide",
}


class Failed(Exception):
    pass


def run(args, cwd, timeout=300, env=None):
    clean = {
        "PATH": os.environ["PATH"],
        "HOME": str(cwd),
        "TMPDIR": tempfile.gettempdir(),
        "CI": "1",
        "npm_config_ignore_scripts": "true",
        "npm_config_audit": "false",
        "npm_config_fund": "false",
        "npm_config_legacy_peer_deps": "false",
        "npm_config_cache": str(WORK / "npm-cache"),
    }
    try:
        done = subprocess.run(
            args,
            cwd=cwd,
            env=env or clean,
            timeout=timeout,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        raise Failed(f"timed out after {timeout}s") from None
    if done.returncode:
        output = re.sub(r"\x1b\[[0-9;]*m", "", done.stderr + "\n" + done.stdout)
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        errors = [
            line
            for line in lines
            if re.search(r"error|not found", line, re.IGNORECASE)
            and not re.search(r"SwiftCompile|Something went wrong|^- ", line)
        ]
        if "ENOSPC" in output or "No space left" in output:
            sys.exit("Disk full. Nothing was saved.")
        raise Failed((errors or lines or ["failed"])[0].replace(str(cwd), "")[:160])
    return done.stdout


def fetch(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (catalog link check)"})
    with urlopen(request, timeout=20) as response:
        return response.read()


def bundle(folder, entry):
    """Resolve and compile everything the entry reaches. Returns gzip kB, or None."""
    (folder / "entry.tsx").write_text(entry)
    base = [
        str(WORK / "tools/node_modules/.bin/esbuild"),
        "entry.tsx",
        "--bundle",
        "--minify",
        "--format=esm",
        "--jsx=automatic",
        "--outdir=out",
        "--log-limit=5",
        "--conditions=svelte",
        "--main-fields=module,browser,main",
        "--loader:.js=jsx",
        *(f"--loader:.{kind}=empty" for kind in ASSETS),
        *(f"--external:{name}" for name in HOST),
        *(f"--external:{name}/*" for name in HOST),
    ]
    own = entry.split('"')[1]
    for args in (base, [*base, "--platform=node"]):
        shutil.rmtree(folder / "out", ignore_errors=True)
        try:
            run(args, folder)
            break
        except Failed as error:
            why = str(error)
            # Needs a framework compiler, or has no root import. The install itself worked.
            if re.search(r"\.(svelte|vue|astro|node)\b", why) or f'"{own}"' in why:
                return None
            if "Could not resolve" not in why or args is not base:
                raise
    scripts = (folder / "out").glob("*.js")
    return round(sum(len(gzip.compress(p.read_bytes())) for p in scripts) / 1024, 1)


def npm(name, folder):
    (folder / "package.json").write_text('{"private": true}')
    run(["npm", "install", *COMPANIONS.get(name, [name])], folder)
    manifest = json.loads((folder / "node_modules" / name / "package.json").read_text())
    peers = manifest.get("peerDependencies") or {}
    optional = manifest.get("peerDependenciesMeta") or {}
    license_id = manifest.get("license")
    result = {
        "version": manifest["version"],
        "license": license_id if isinstance(license_id, str) else "undeclared",
        "peers": {p: v for p, v in peers.items() if p not in optional},
    }
    kilobytes = bundle(folder, f'export * from "{name}";')
    return result | (
        {"status": "installs"}
        if kilobytes is None
        else {"status": "builds", "kb": kilobytes}
    )


def sources(folder):
    files = (
        p
        for part in ("app", "components", "hooks", "lib", "src")
        for p in (folder / part).rglob("*")
    )
    return {p for p in files if p.suffix in (".ts", ".tsx", ".js", ".jsx")}


def item_names(namespace):
    """Installable names from the registry's index. Empty if it publishes none."""
    template = DIRECTORY[namespace]
    for path in (template.replace("{style}", STYLE), template.replace("{style}/", "")):
        try:
            index = json.loads(fetch(path.replace("{name}", "registry")))
            entries = index["items"] if isinstance(index, dict) else index
            kinds = ["registry:ui", "registry:component", "registry:block"]
            entries = [e for e in entries if e.get("type") in kinds]
            entries.sort(key=lambda e: kinds.index(e["type"]))
            # Only names that are safe to paste into a command.
            names = [
                e["name"] for e in entries if re.fullmatch(r"[\w.-]+", str(e["name"]))
            ]
            # hero-01 to hero-40, or a JS and TS copy of each item, need one entry.
            first = {}
            for name in names:
                first.setdefault(re.sub(r"(-?\d+|-(JS|TS)-(CSS|TW))$", "", name), name)
            return list(first.values())
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return []


def add_item(items, namespace, folder):
    """Install with the real shadcn CLI, then compile the files it wrote."""
    subprocess.run(["cp", "-cR", f"{WORK}/app/.", str(folder)], check=True)
    if namespace:
        config = COMPONENTS | {"registries": {namespace: DIRECTORY[namespace]}}
        (folder / "components.json").write_text(json.dumps(config))
    before = sources(folder)
    run(
        [str(WORK / "tools/node_modules/.bin/shadcn"), "add", *items, "-y", "-o"],
        folder,
    )
    added = sorted(sources(folder) - before)
    if not added:
        raise Failed("item installed no component files")
    lines = [
        f'export * as m{i} from "./{p.relative_to(folder)}";'
        for i, p in enumerate(added)
    ]
    bundle(folder, "\n".join(lines))


def registry(target, folder):
    if not target.startswith("@") or target.startswith("@shadcn/"):
        add_item(target.removeprefix("@shadcn/").split("+"), None, folder)
        return {"status": "builds"}
    namespace, _, item = target.partition("/")
    if namespace not in DIRECTORY:
        raise Failed("not in the shadcn directory")
    names = item_names(namespace)
    if not names and not item:
        return {
            "status": "unchecked",
            "why": "publishes no item index; prove one with --try",
        }
    result, errors = {}, {}
    # One bad item should not condemn a registry, so sample up to three.
    for name in [item] if item else names[:3]:
        attempt = folder / name
        attempt.mkdir(parents=True)
        try:
            add_item([f"{namespace}/{name}"], namespace, attempt)
            result = dict[str, object](status="builds", sample=f"{namespace}/{name}")
            break
        except Failed as error:
            errors[name] = str(error)
    if not result:
        raise Failed("; ".join(f"{k}: {v}" for k, v in errors.items())[:240])
    if errors:
        result["broken"] = list(errors)
    # The names belong to the registry, so rows for a single item do not repeat them.
    return result | ({"items": names} if names and not item else {})


def github(repo):
    env = dict(os.environ)
    data = json.loads(run(["gh", "api", f"repos/{repo}"], WORK, 30, env))
    result = {"license": (data.get("license") or {}).get("spdx_id") or "undeclared"}
    if result["license"] == "NOASSERTION":
        result["license"] = "custom"
    if data.get("archived"):
        result["archived"] = True
    return result | {"pushed": data["pushed_at"][:10]}


def swift(repo, folder):
    result = github(repo)
    url = f"https://github.com/{repo}"
    refs = run(["git", "ls-remote", "--tags", "--refs", url], folder)
    versions = re.findall(r"refs/tags/(v?\d+\.\d+(?:\.\d+)?)$", refs, re.MULTILINE)
    tag = max(
        versions, key=lambda v: [int(n) for n in re.findall(r"\d+", v)], default=None
    )
    branch = ["--branch", tag] if tag else []
    run(["git", "clone", "-q", "--depth=1", *branch, url, "src"], folder)
    result["version"] = tag or "untagged"
    cache = ["--cache-path", str(WORK / "swift-cache")]
    package = json.loads(
        run(["swift", "package", *cache, "dump-package"], folder / "src")
    )
    minimums = {p["platformName"]: p["version"] for p in package["platforms"]}
    names = {"ios": "iOS", "macos": "macOS"}
    result["minimum"] = [f"{names[k]} {v}" for k, v in minimums.items() if k in names]
    sdk_version = run(
        ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"], folder
    ).strip()
    errors = []
    for sdk, triple in (
        ("macosx", None),
        ("iphonesimulator", f"arm64-apple-ios{sdk_version}-simulator"),
    ):
        args = ["swift", "build", "--scratch-path", f"../{sdk}", *cache]
        if triple:
            path = run(["xcrun", "--sdk", sdk, "--show-sdk-path"], folder).strip()
            args += ["--triple", triple, "--sdk", path]
        try:
            run(args, folder / "src", 900)
            result.setdefault("built", []).append("macOS" if sdk == "macosx" else "iOS")
        except Failed as error:
            errors.append(str(error))
    if "built" not in result:
        raise Failed(errors[-1])
    return result | {"status": "builds"}


def link(url):
    try:
        fetch(url)
    except HTTPError as error:
        if error.code in (404, 410):
            raise Failed(f"HTTP {error.code}") from None
        return {"status": "unchecked", "why": f"site refused the check ({error.code})"}
    return {"status": "live"}


def check(key):
    kind, target = key.split(":", 1)
    folder = Path(tempfile.mkdtemp(dir=WORK))
    try:
        if kind == "npm":
            result = npm(target, folder)
        elif kind == "shadcn":
            result = registry(target, folder)
        elif kind == "swift":
            result = swift(target, folder)
        elif kind == "repo":
            result = {"status": "live"} | github(target)
        else:
            result = link(target)
    except (Failed, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        result = {"status": "failed", "why": str(error)}
    shutil.rmtree(folder, ignore_errors=True)
    return key, result | {"checked": date.today().isoformat()}


def prepare(keys):
    """Install the shared tools once; each check gets its own copy of the app."""
    tools, app = WORK / "tools", WORK / "app"
    for folder in (tools, app / "app", app / "lib"):
        folder.mkdir(parents=True)
    if any(k.startswith(("npm:", "shadcn:")) for k in keys):
        (tools / "package.json").write_text('{"private": true}')
        run(["npm", "install", "esbuild", "shadcn"], tools)
    if any(k.startswith("shadcn:") for k in keys):
        for entry in json.loads(fetch(find.DIRECTORY)):
            DIRECTORY[entry["name"]] = entry["url"]
        (app / "package.json").write_text('{"name": "app", "private": true}')
        packages = (
            "next react react-dom tailwindcss clsx tailwind-merge typescript @types/react "
            "class-variance-authority lucide-react radix-ui tw-animate-css"
        )
        run(["npm", "install", *packages.split()], app)
        (app / "components.json").write_text(json.dumps(COMPONENTS))
        paths = {"compilerOptions": {"jsx": "preserve", "paths": {"@/*": ["./*"]}}}
        (app / "tsconfig.json").write_text(json.dumps(paths))
        (app / "next.config.ts").write_text("export default {}")
        (app / "app/globals.css").write_text('@import "tailwindcss";\n')
        (app / "lib/utils.ts").write_text(
            'import { clsx, type ClassValue } from "clsx";\n'
            'import { twMerge } from "tailwind-merge";\n'
            "export const cn = (...i: ClassValue[]) => twMerge(clsx(i));\n"
        )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("terms", nargs="*")
    parser.add_argument("--try", dest="attempt", metavar="ITEM")
    parser.add_argument("--failed", action="store_true")
    parser.add_argument(
        "--new", action="store_true", help="verify only entries missing from verified.json"
    )
    args = parser.parse_args()
    known = find.proofs()
    titles = {}
    for title, url, _, _, install, *_ in find.local(None):
        for key in find.targets(install, url, adapters=True):
            titles.setdefault(key, title)
        if install.startswith("`npm i "):
            for package in (packages := list(find.package_names(install))):
                COMPANIONS.setdefault(package, packages)
    if args.attempt:
        if re.match(r"^(npm|shadcn|swift|repo|link):", args.attempt):
            keys = [args.attempt]
        else:
            namespaced = args.attempt.split("/")[0] in {
                k[7:].split("/")[0] for k in titles if k.startswith("shadcn:@")
            }
            if not namespaced and args.attempt.startswith("@") and "/" in args.attempt:
                try:
                    live_ns = {
                        e["name"]
                        for e in json.loads(fetch(find.DIRECTORY))
                        if isinstance(e, dict) and "name" in e
                    }
                    namespaced = args.attempt.split("/")[0] in live_ns
                except (OSError, ValueError):
                    pass
            is_item = namespaced or args.attempt.startswith("https://")
            keys = [("shadcn:" if is_item else "npm:") + args.attempt]
    else:
        keys = [
            k
            for k, title in titles.items()
            if not args.terms
            or any(t.lower() in f"{k} {title}".lower() for t in args.terms)
            if not args.failed or known.get(k, {}).get("status") == "failed"
            if not args.new or k not in known
        ]
    if not keys:
        parser.error("nothing in the catalog matches")
    needed = 3 if args.attempt else 15
    if shutil.disk_usage(WORK).free < needed * 1e9:
        sys.exit(f"Needs {needed} GB of free disk space.")
    try:
        prepare(keys)
    except (Failed, OSError) as error:
        sys.exit(f"Could not set up the throwaway project: {error}")
    results = {}
    # Each Swift build already uses several cores, so fewer run at once.
    with ThreadPoolExecutor(8) as light, ThreadPoolExecutor(3) as heavy:
        jobs = [
            (heavy if k.startswith("swift:") else light).submit(check, k) for k in keys
        ]
        for job in as_completed(jobs):
            key, result = job.result()
            results[key] = result
            detail = (
                result.get("why") or result.get("version") or result.get("sample", "")
            )
            print(f"{result['status']:9} {key} {detail}", flush=True)
    if args.attempt:
        sys.exit(any(r["status"] == "failed" for r in results.values()))
    saved = {k: v for k, v in find.proofs().items() if k in titles} | results
    rows = (
        f"{json.dumps(k)}: {json.dumps(saved[k], ensure_ascii=False)}"
        for k in sorted(saved)
    )
    find.VERIFIED.write_text("{\n" + ",\n".join(rows) + "\n}\n")


# Registries that document a components.json entry but are not in the directory.
DIRECTORY = {"@pdfcn": "https://www.pdfcn.dev/r/{name}.json"}
COMPANIONS = {}

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="ui-verify-") as scratch:
        WORK = Path(scratch).resolve()
        main()
