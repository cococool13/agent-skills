import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import find


class SearchTests(unittest.TestCase):
    def best(self, query, platform, *packages):
        return find.rank(find.local(platform), query, set(packages))[0][1]

    def test_all_catalog_links(self):
        rows = list(find.local(None))
        self.assertTrue(rows)
        for name, url, *_ in rows:
            self.assertRegex(url, r"^https://\S+$", name)
        self.assertTrue(self.best("AppKit", None).startswith("AppKit "))

    def test_declared_dependencies(self):
        self.assertIn("Base UI Drawer", self.best("drawer", "react", "@base-ui/react"))
        self.assertIn("Sonner", self.best("toast", "react", "sonner"))
        self.assertIn("Reka UI", self.best("combobox", "vue", "reka-ui"))
        self.assertIn("Bits UI", self.best("dialog", "svelte", "bits-ui"))

    def test_platform_and_intent(self):
        cases = [
            ("animated counter", "react", "NumberFlow"),
            ("animated counter", "macos", "numericText"),
            ("bottom sheet", "rn", "Gorhom"),
            ("bottom sheet", "android", "Material 3"),
            ("sheet", "ios", "SwiftUI"),
            ("motion text", "react", "Motion Primitives"),
            ("shared element", "ios", "SwiftUI Animation"),
            ("popover", "macos", "SwiftUI"),
            ("animated list", "rn", "Reanimated"),
            ("animation", "svelte", "Svelte transitions"),
            ("animation", "vue", "Motion for Vue"),
            ("motion", "react", "Motion ("),
            ("scroll animation", "react", "GSAP"),
            ("virtual list", "react", "React Virtuoso"),
            ("drag and drop", "react", "dnd kit"),
            ("command palette", "react", "cmdk"),
            ("lazy list", "android", "Compose Foundation"),
            ("date range picker", "react", "React DayPicker"),
            ("bottom sheet", "ios", "SwiftUI"),
            ("layout animation", "react", "Motion ("),
            ("gesture animation", "rn", "Reanimated"),
        ]
        for query, platform, name in cases:
            with self.subTest(platform=platform, query=query):
                self.assertIn(name, self.best(query, platform))
        self.assertFalse(
            any(name == "Gorhom Bottom Sheet" for name, *_ in find.local("react"))
        )

    def test_project_cli(self):
        cases = [
            ({"expo": "1", "react": "1"}, "toast", "rn", "Burnt"),
            ({"react": "1", "@dnd-kit/core": "1"}, "sortable list", "react", "dnd kit"),
            ({"vue": "1", "reka-ui": "1"}, "drawer", "vue", "Reka UI"),
        ]
        with TemporaryDirectory() as folder:
            manifest = Path(folder) / "package.json"
            for deps, query, platform, expected in cases:
                manifest.write_text(
                    json.dumps({"dependencies": deps, "peerDependencies": None})
                )
                out, err = io.StringIO(), io.StringIO()
                with (
                    patch("sys.argv", ["find.py", query, "--project", folder]),
                    redirect_stdout(out),
                    redirect_stderr(err),
                ):
                    find.main()
                self.assertIn("Inferred platform: " + platform, err.getvalue())
                self.assertTrue(out.getvalue().splitlines()[1].startswith(expected))
            with redirect_stderr(io.StringIO()):
                manifest.write_text("invalid")
                self.assertEqual(find.dependencies(Path(folder)), set())

    def test_package_identity(self):
        for _, line in find.rank(
            find.local("react"), "button", {"shadcn", "npx", "latest"}
        ):
            self.assertNotIn("[declared:", line)
        self.assertIn(
            "[declared: @radix-ui/react-dialog]",
            self.best("dialog", "react", "@radix-ui/react-dialog"),
        )
        self.assertIn(
            "[declared: framer-motion]",
            self.best("animation", "react", "framer-motion"),
        )
        self.assertIn("[MIT + CC]", self.best("React Bits", "react"))

    def test_inflections_and_synonyms(self):
        for word in ("tooltip", "table", "popover", "list"):
            self.assertEqual(
                find.rank(find.local("react"), word, set()),
                find.rank(find.local("react"), word + "s", set()),
            )
        self.assertEqual(
            self.best("datepicker", "react"), self.best("date picker", "react")
        )
        self.assertIn("dnd kit", self.best("sortable list", "react"))
        self.assertIn("SwiftUI", self.best("swipe to delete", "ios"))

    def test_adapters_and_primitives(self):
        for query, platform, package in [
            ("dropdown", "react", "@radix-ui/react-dropdown-menu"),
            ("modal", "react", "@radix-ui/react-dialog"),
            ("popover", "react", "@radix-ui/react-popover"),
            ("alert dialog", "react", "@radix-ui/react-alert-dialog"),
            ("tooltip", "react", "@floating-ui/react"),
            ("checkbox", "react", "@base-ui-components/react"),
            ("combobox", "vue", "@ark-ui/vue"),
            ("table", "vue", "@tanstack/vue-table"),
            ("counter", "vue", "@number-flow/vue"),
            ("carousel", "vue", "embla-carousel-vue"),
            ("menu", "vue", "@headlessui/vue"),
            ("virtual", "svelte", "@tanstack/svelte-virtual"),
        ]:
            with self.subTest(package=package):
                self.assertIn(
                    f"[declared: {package}]", self.best(query, platform, package)
                )
        self.assertNotIn(
            "[declared:", self.best("dialog", "react", "@radix-ui/react-alert-dialog")
        )

    def test_search_coverage(self):
        for query, platform, expected in [
            ("drag to reorder list", "react", "dnd kit"),
            ("skeleton", "react", "shadcn/ui Skeleton"),
            ("icons", "ios", "SF Symbols"),
            ("fluent ui", "react", "@fluentui/react-components"),
            ("starlight", "web", "Starlight"),
            ("markdown", "react", "react-markdown"),
            ("toast", "vue", "vue-sonner"),
            ("toast", "svelte", "svelte-sonner"),
            ("drawer", "svelte", "vaul-svelte"),
            ("carousel", "ios", "TabView"),
        ]:
            with self.subTest(query=query, platform=platform):
                self.assertIn(expected, self.best(query, platform))
        results = find.rank(find.local("react"), "shared element transition", set())
        self.assertTrue(any(line.startswith("Motion (") for _, line in results))

    def test_partial_matches_explain_gaps(self):
        result = self.best("animated sortable list", "react")
        self.assertIn("dnd kit", result)
        self.assertIn("[unmatched: animated]", result)

    def test_live_data(self):
        rows = [
            None,
            {},
            {
                "name": "@sample",
                "description": "Drawer\x1b[31m",
                "homepage": "https://example.org",
            },
        ]
        with patch.object(
            find, "urlopen", return_value=io.BytesIO(json.dumps(rows).encode())
        ):
            results = find.rank(find.live(), "drawer", set())
        self.assertEqual(len(results), 1)
        self.assertNotIn("\x1b", results[0][1])

    def test_offline_fallback(self):
        output, errors = io.StringIO(), io.StringIO()
        with (
            patch("sys.argv", ["find.py", "drawer", "--live"]),
            patch.object(find, "urlopen", side_effect=TimeoutError),
            redirect_stdout(output),
            redirect_stderr(errors),
        ):
            find.main()
        self.assertIn("Base UI Drawer", output.getvalue())
        self.assertIn("Registry unavailable", errors.getvalue())

    def test_every_entry_has_proof(self):
        for title, url, _, _, install, *_ in find.local(None):
            for key in find.targets(install, url, adapters=True):
                self.assertIn(key, find.PROOFS, f"run verify.py for {title}")

    def test_proof_is_shown_and_failures_sink(self):
        self.assertIn("✓ vaul@", self.best("Vaul", "react"))
        self.assertEqual(find.proof("Built-in", "https://developer.apple.com/x"), "")
        rows = [
            (
                name,
                f"https://{name}.example",
                "React",
                "Widget",
                f"`npm i {name}`",
                "MIT",
                False,
                name,
            )
            for name in ("broken", "working")
        ]
        seen = {
            "npm:broken": {"status": "failed", "why": "no", "checked": "2026-01-01"},
            "npm:working": {
                "status": "builds",
                "version": "1.0.0",
                "checked": "2026-01-01",
            },
        }
        with patch.object(find, "PROOFS", seen):
            results = [line for _, line in find.rank(rows, "widget", set())]
        self.assertTrue(results[0].startswith("working"))
        self.assertIn("✗ broken failed: no", results[1])

    def test_items_by_name(self):
        seen = {
            "shadcn:@a": {"items": ["logo-marquee", "marquee"]},
            "shadcn:@b": {"items": ["AnimatedList-TS-TW"]},
        }
        with patch.object(find, "PROOFS", seen):
            self.assertEqual(find.items("marquees"), ["@a/marquee"])
            self.assertEqual(find.items("animated list"), ["@b/AnimatedList-TS-TW"])

    def test_tiers_and_new_craft_coverage(self):
        labs = list(find.local("ios", tier="lab"))
        self.assertTrue(any(title == "60fps" for title, *_ in labs))
        self.assertFalse(any(title == "Wave" for title, *_ in labs))
        installs = list(find.local("ios", tier="install"))
        self.assertTrue(any(title == "Wave" for title, *_ in installs))
        self.assertFalse(any(title == "60fps" for title, *_ in installs))
        extracts = list(find.local("react", tier="extract"))
        self.assertTrue(any(title == "Rhoe" for title, *_ in extracts))
        for query, platform, tier, expected in [
            ("60fps", "ios", "lab", "60fps"),
            ("metal shader", "ios", "install", "ShaderKit"),
            ("metal shader", "ios", "extract", "Inferno"),
            ("notch", "macos", "install", "DynamicNotchKit"),
            ("dialkit", "react", "install", "DialKit"),
            ("sound", "react", "extract", "soundcn"),
            ("haptics", "ios", "install", "Haptica"),
        ]:
            with self.subTest(query=query, platform=platform, tier=tier):
                results = find.rank(find.local(platform, tier=tier), query, set())
                self.assertTrue(
                    any(expected in line for _, line in results),
                    f"expected {expected} for {query!r}, got {results[:3]}",
                )

    def test_live_apple_motionbook(self):
        payload = {
            "libraries": [
                {
                    "name": "SampleSpring",
                    "githubUrl": "https://github.com/example/SampleSpring",
                    "category": "Animation",
                    "description": "Interruptible spring\x1b[31m",
                },
                {"name": "Bad", "githubUrl": "http://insecure.example"},
            ]
        }
        with patch.object(
            find, "urlopen", return_value=io.BytesIO(json.dumps(payload).encode())
        ):
            results = find.rank(find.live_apple(), "spring", set())
        self.assertEqual(len(results), 1)
        self.assertIn("SampleSpring", results[0][1])
        self.assertNotIn("\x1b", results[0][1])


if __name__ == "__main__":
    unittest.main()
