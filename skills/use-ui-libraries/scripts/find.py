"""Search local component leads and optionally the public shadcn directory."""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.request import urlopen

CATALOG = Path(__file__).resolve().parents[1] / "CATALOG.md"
VERIFIED = CATALOG.with_name("verified.json")
DIRECTORY = "https://ui.shadcn.com/r/registries.json"
MOTIONBOOK_CATALOG = "https://raw.githubusercontent.com/younatics/MotionBook/master/catalog.json"
PLATFORMS = {
    "react": r"\bReact\b(?! Native)",
    "vue": "Vue",
    "solid": "Solid",
    "svelte": "Svelte",
    "angular": "Angular",
    "web": "Web|Vanilla|HTML|JS/TS|Astro",
    "astro": "Astro",
    "ios": "iOS|Apple|Swift(?!UI)",
    "macos": "macOS|Apple|Swift(?!UI)",
    "android": "Android",
    "rn": "React Native|\\bRN\\b|Expo",
}
TIERS = ("install", "extract", "lab")
PLURAL_BASES = (
    "drawer sheet dialog modal dropdown menu button tab animation counter number list popover "
    "marquee chart table tooltip snackbar toast notification picker slider control transition carousel "
    "spring gesture input form icon alert palette card row panel calendar accordion shader orb sound "
    "haptic effect lab gallery reference switch dial knob gauge sparkline waveform tour spotlight "
    "filter badge caret loader"
)
PLURALS = {word + "s": word for word in PLURAL_BASES.split()}
PLURALS.update(
    {
        "checkboxes": "checkbox",
        "switches": "switch",
        "comboboxes": "combobox",
        "galleries": "gallery",
        "libraries": "library",
    }
)
ALIASES = [
    "drawer sheet",
    "dialog modal",
    "dropdown menu",
    "combobox autocomplete typeahead",
    "motion animation animated animate",
    "counter number numeric numerictext odometer",
    "virtual virtualization virtualized virtualizing",
    "palette command cmdk",
    "drag draggable sortable dnd",
    "chart graph sparkline gauge",
    "snackbar toast",
    "shader glsl metal webgl webgpu",
    "glass liquid translucent blur backdrop",
    "haptic haptics tactile corehaptics",
    "sound sfx audio foley",
    "notch island menubar",
    "morph morphing hero shared transition",
    "prototype switcher tuner dialkit",
    "segmented tab pill toggle",
    "gallery inspiration reference lab 60fps",
    "scroll parallax",
    "knob dial slider scrubber",
    "waveform spectrum equalizer",
    "onboarding tour spotlight",
    "lightbox photo viewer",
    "hotkey shortcut keybinding",
    "caret cursor typing",
    "streaming stream llm",
]
RELATED = {word: set(group.split()) for group in ALIASES for word in group.split()}


def words(value):
    value = re.sub(r"\bdatepicker(s?)\b", r"date picker\1", value.lower())
    return {PLURALS.get(w, w) for w in re.findall(r"[a-z0-9]+", value)}


def dependencies(project):
    try:
        data = json.loads((project / "package.json").read_text())
        groups = [
            data.get(k) or {}
            for k in (
                "dependencies",
                "devDependencies",
                "peerDependencies",
                "optionalDependencies",
            )
        ]
        if not all(isinstance(group, dict) for group in groups):
            raise ValueError("Expected dependency maps")
        return {package for group in groups for package in group}
    except FileNotFoundError:
        return set()
    except (OSError, ValueError, AttributeError) as error:
        print(f"Skipping project inference: {error}", file=sys.stderr)
        return set()


def proofs():
    try:
        return json.loads(VERIFIED.read_text())
    except FileNotFoundError:
        return {}


PROOFS = proofs()


def infer(packages):
    if {"expo", "react-native"} & packages:
        return "rn"
    targets = {
        "vue": "vue",
        "nuxt": "vue",
        "svelte": "svelte",
        "solid-js": "solid",
        "@angular/core": "angular",
        "react": "react",
        "next": "react",
    }
    matches = {targets[p] for p in packages if p in targets}
    return matches.pop() if len(matches) == 1 else None


def package_names(install):
    if re.match(
        r"^(Browse|Inspect|MCP|Download|Guidance|Copy|Extract|Clone|Read |Web app|Built-in|Gradle|SwiftPM)",
        install,
    ):
        return
    for snippet in re.findall(r"`([^`]+)`", install):
        args = re.sub(r"^(npm i |npx expo install )", "", snippet)
        if args == snippet and " " in args:
            continue
        for arg in args.split():
            if re.search(r"\.(txt|json|md|dev|com|io|org|app|design|swift|metal)$", arg):
                continue
            if re.fullmatch(r"(?:@[a-z0-9._-]+/)?[a-z][a-z0-9._-]*", arg):
                yield arg


# Catalog examples often show the React adapter. Only substitute known equivalents.
ADAPTERS = {
    "@ark-ui/react": ("vue", "svelte", "solid"),
    "@tanstack/react-table": ("vue", "svelte", "solid"),
    "@tanstack/react-virtual": ("vue", "svelte", "solid"),
    "@number-flow/react": ("vue", "svelte"),
    "@headlessui/react": ("vue",),
    "embla-carousel-react": ("vue", "svelte"),
    "@heroicons/react": ("vue",),
}


def adapter(install, platform):
    for package in package_names(install):
        if (
            platform in ("ios", "macos", "android", "rn")
            and "react" in package
            and "native" not in package
        ):
            continue
        if (
            platform in ("vue", "svelte", "solid", "angular", "astro", "web")
            and "react" in package
        ):
            continue
        return package
    registry = re.search(r" add (@[a-z0-9.-]+/[^ `]+)", install)
    return registry[1] if registry else ""


def targets(install, url, adapters=False):
    """Keys into verified.json for whatever this row installs, or its link."""
    if "SwiftPM" in install:
        repo = re.search(r"github\.com/([\w.-]+/[\w.-]+)", install + " " + url)
        return ["swift:" + repo[1]] if repo else []
    if re.match(r"Built-in|Gradle", install) or "developer." in url:
        return []
    added = re.search(r"shadcn@latest add ([^`]+)", install)
    if added and "<url>" not in added[1]:
        item = added[1].split()[0]
        if item.startswith("@"):
            return ["shadcn:" + item.replace("/<item>", "")]
        if "<item>" not in item:
            official = "@shadcn/" + "+".join(added[1].split())
            return ["shadcn:" + (item if "://" in item else official)]
    packages = [
        p
        for p in package_names(install)
        if not re.search(r"^(androidx|com|blocks)\.|-ios$", p)
        and "npx shadcn" not in install
    ]
    if adapters:
        packages += [
            p.replace("react", framework)
            for p in packages
            for framework in ADAPTERS.get(p, ())
        ]
    if packages:
        return ["npm:" + p for p in packages]
    repo = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)", url)
    return ["repo:" + repo[1]] if repo else ["link:" + url]


def proof(install, url):
    """What verify.py last observed, on one line. Never a claim about untested items."""
    lines = []
    for key in targets(install, url):
        seen = PROOFS.get(key)
        if not seen or key.startswith("link:") and seen["status"] == "live":
            continue
        name, status = key.split(":", 1)[1], seen["status"]
        if status in ("failed", "unchecked"):
            facts = [
                f"{'✗' if status == 'failed' else '?'} {name} {status}: {seen['why']}"
            ]
        else:
            version = f"@{seen['version']}" if "version" in seen else ""
            facts = [f"✓ {seen.get('sample', name)}{version} {status}"]
            if "built" in seen:
                facts[0] += " for " + " and ".join(seen["built"])
            if seen.get("minimum"):
                facts.append("needs " + ", ".join(seen["minimum"]))
            if "license" in seen:
                facts.append(seen["license"])
            if seen.get("kb", 0) >= 1:
                facts.append(f"{seen['kb']:.0f} kB gzip whole package")
            if seen.get("peers"):
                facts.append(
                    "peers " + ", ".join(f"{p} {v}" for p, v in seen["peers"].items())
                )
            if seen.get("archived"):
                facts.append("ARCHIVED")
            if seen.get("broken"):
                facts.append("broken items: " + ", ".join(seen["broken"]))
        lines.append("\n    " + " · ".join([*facts, seen["checked"]]))
    return "".join(lines)


def items(query, limit=8):
    """Installable registry items whose own name covers the query, closest first."""
    terms = words(query)
    found = []
    for key, seen in PROOFS.items():
        for name in seen.get("items", ()):
            spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)
            if terms <= words(spaced):
                found.append((len(words(spaced)), f"{key[7:]}/{name}"))
    nearest = {}
    for _, item in sorted(
        found
    ):  # One per registry, so a big one cannot crowd out the rest.
        nearest.setdefault(item.split("/")[0], item)
    return list(nearest.values())[:limit]


def entry_tier(install, url="", note=""):
    """Classify an entry as install (package/SDK), extract (copy/registry/recipes), or lab (gallery/playground)."""
    low = install.lower()
    if any(
        token in low
        for token in (
            "browse",
            "guidance",
            "web app",
            "inspect",
            "read ",
            "download",
            "mcp",
            "llms.txt",
            "api",
        )
    ) and not any(
        token in low
        for token in (
            "npm i",
            "npx expo",
            "swiftpm",
            "gradle",
            "shadcn@latest add",
            "copy",
            "extract",
        )
    ):
        return "lab"
    if any(
        token in low
        for token in (
            "shadcn@latest add",
            "copy",
            "extract",
            "clone",
            "cli copies",
            "cli writes",
            "npx skills add",
            "npx swiftpieces",
            "npx kinetik-ui",
            "npx hyperiux",
            "registry",
        )
    ):
        return "extract"
    if (
        any(
            token in low
            for token in (
                "npm i",
                "npx expo",
                "npx create",
                "npx astro",
                "npx visual-riffs",
                "npx transitions-dev",
                "swiftpm",
                "gradle",
                "built-in",
                "pip install",
                "appkit",
                "uikit",
                "sdk",
                "browser api",
                "svelte/transition",
                "androidx.",
                "@",
            )
        )
        or list(package_names(install))
    ):
        return "install"
    return "lab" if "inspiration" in note.lower() or "gallery" in note.lower() else "extract"


def local(platform, tier=None):
    for line in CATALOG.read_text().splitlines():
        if not line.startswith("| ["):
            continue
        name, target, *details = map(str.strip, line.strip("|").split("|"))
        shared = platform in (
            "react",
            "vue",
            "svelte",
            "solid",
            "angular",
            "astro",
        ) and (target in ("Web", "Any web", "Any JS/TS") or target.startswith("Web,"))
        if (
            platform
            and not shared
            and not re.search(PLATFORMS[platform], target, re.IGNORECASE)
        ):
            continue
        for link in re.split(r"(?<=\)) [/+] (?=\[)", name):
            title, url = link[1:-1].split("](", 1)
            if len(details) != 3:  # Discovery directories are not components.
                continue
            license_hint, install = details[:2]
            if tier and entry_tier(install, url, details[-1]) != tier:
                continue
            if platform == "react" and title == "Floating UI":
                install = "`@floating-ui/react` `@floating-ui/dom`"
            if platform in ("vue", "svelte", "solid"):
                for package in package_names(install):
                    if platform in ADAPTERS.get(package, ()):
                        install = install.replace(
                            package, package.replace("react", platform)
                        )
            yield (
                title,
                url,
                target,
                details[-1],
                install,
                license_hint,
                shared,
                adapter(install, platform),
            )


def live_apple():
    """Fetch live iOS/macOS motion library leads from MotionBook's catalog.json."""
    with urlopen(MOTIONBOOK_CATALOG, timeout=8) as response:
        payload = json.load(response)
    entries = payload.get("libraries") if isinstance(payload, dict) else payload
    if not isinstance(entries, list):
        raise TypeError("Unexpected MotionBook catalog format")
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name") or entry.get("title")
        url = entry.get("githubUrl") or entry.get("github") or entry.get("url")
        desc = entry.get("description") or entry.get("summary") or ""
        category = entry.get("category") or ""
        if not all(isinstance(x, str) for x in (name, url)):
            continue
        if re.fullmatch(r"https://[^\s\x00-\x1f]+", url) and url.isprintable():
            note = f"{category}: {desc}".strip(": ")
            clean = "".join(c if c.isprintable() else " " for c in note)
            yield (
                "".join(c if c.isprintable() else " " for c in name),
                url,
                "iOS",
                " ".join(clean.split())[:200],
                "",
                "",
                False,
                "",
            )


def live():
    with urlopen(DIRECTORY, timeout=8) as response:
        entries = json.load(response)
    if not isinstance(entries, list):
        raise TypeError("Unexpected directory format")
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name, url, description = (
            entry.get(k) for k in ("name", "homepage", "description")
        )
        if not all(isinstance(x, str) for x in (name, url, description)):
            continue
        if re.fullmatch(r"@[\w.-]+", name) and re.fullmatch(
            r"https://[^\s\x00-\x1f]+", url
        ):
            clean = "".join(c if c.isprintable() else " " for c in description)
            if url.isprintable():
                yield (
                    name,
                    url,
                    "registry",
                    " ".join(clean.split())[:200],
                    "",
                    "",
                    False,
                    "",
                )


def rank(rows, query, installed):
    terms = words(query) - {"a", "an", "and", "for", "in", "the", "to", "with"}
    results = {}
    expanded = terms.union(*(RELATED.get(t, ()) for t in terms))
    for title, url, platform, note, install, license_hint, shared, handle in rows:
        names = words(title)
        tokens = names | words(note)
        missing = {t for t in terms - tokens if not RELATED.get(t, set()) & tokens}
        hits = len(terms) - len(missing)
        if not hits:
            continue
        packages = set(package_names(install))
        if title == "Motion":
            packages.add("framer-motion")
        if "@base-ui/react" in packages:
            packages.add("@base-ui-components/react")
        if title == "Radix UI":
            packages.update(
                p
                for p in installed
                if p.startswith("@radix-ui/react-")
                and words(p.split("react-", 1)[1]) <= expanded
            )
        matches = sorted(installed & packages)
        if (
            title == "Radix UI"
            and "dialog" in expanded
            and "@radix-ui/react-alert-dialog" in installed
            and "alert" not in terms
        ):
            note += " Project declares alert-dialog. Check whether the task needs an alert or a general dialog."
        exact = query.strip().casefold() == title.casefold()
        evidence = proof(install, url)
        is_code = entry_tier(install, url, note) != "lab"
        official_sdk = (
            license_hint in ("Apple SDK", "Built-in", "SDK")
            or "developer.android.com" in url
        )
        score = (
            hits,
            exact,
            bool(matches),
            # Prefer the working control over a matching visual effect.
            len(missing - RELATED["motion"]) == 0,
            is_code,
            not shared,
            "✗" not in evidence,
            official_sdk,
            len(terms & names),
            len(terms & tokens),
            "builds" in evidence or "installs" in evidence,
        )
        label = f" [declared: {', '.join(matches)}]" if matches else ""
        if handle and not matches:
            label += f" [{handle}]"
        if license_hint:
            label += f" [{license_hint}]"
        if hits < len(terms):
            label += f" [unmatched: {', '.join(sorted(missing))}]"
        item = (score, f"{title} ({platform}){label} — {note} {url}{evidence}")
        key = (title, url)
        if key not in results or score > results[key][0]:
            results[key] = item
    ordered = sorted(results.values(), key=lambda r: r[0], reverse=True)
    if not ordered:
        return []
    best_hits = ordered[0][0][0]
    return [row for row in ordered if row[0][0] == best_hits or row[0][2]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="+")
    parser.add_argument("-p", "--platform", choices=PLATFORMS)
    parser.add_argument(
        "-t", "--tier", choices=TIERS, help="filter by install, extract, or lab"
    )
    parser.add_argument(
        "--project", type=Path, help="app folder containing package.json"
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="also search live registries (shadcn for React/web; MotionBook for iOS/macOS)",
    )
    parser.add_argument("-n", type=int, default=5)
    args = parser.parse_args()
    if args.n < 1:
        parser.error("choose a positive result count")
    installed = dependencies(args.project) if args.project else set()
    if not args.platform:
        args.platform = infer(installed)
        if args.platform:
            print(f"Inferred platform: {args.platform}", file=sys.stderr)
    if args.live and args.platform not in (None, "react", "web", "ios", "macos"):
        parser.error("live discovery supports react/web (shadcn) and ios/macos (MotionBook)")
    live_source = live_apple if args.platform in ("ios", "macos") else live
    for source in [local, live_source] if args.live else [local]:
        try:
            rows = local(args.platform, args.tier) if source is local else live_source()
            results = rank(rows, " ".join(args.query), installed)
            if source is local:
                print("Catalog")
            elif source is live_apple:
                print("Live Apple motion leads (MotionBook, unverified)")
            else:
                print("Registry leads (unverified)")
            for _, line in results[: args.n]:
                print(line)
            react = source is local and args.platform in (None, "react") and args.tier != "lab"
            if named := items(" ".join(args.query)) if react else []:
                print(
                    "shadcn items by name (prove with verify.py --try): "
                    + ", ".join(named)
                )
            if not results and not named:
                print(
                    "No matches. Try the primitive name or see references/discovery.md."
                )
        except (OSError, ValueError, TypeError) as error:
            if source is local:
                raise
            print(f"Registry unavailable: {error}", file=sys.stderr)


if __name__ == "__main__":
    main()
