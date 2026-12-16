"""Unit tests for shared upgrade-kit helpers."""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


def _load(name: str):
    path = Path(__file__).resolve().with_name(f"{name}.py")
    mod_name = f"{name}_{path.parent.parent.name.replace('-', '_')}"
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ParseInvocationTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load("parse_invocation")

    def test_negated_natural_language_stays_report_only(self):
        res = self.mod.classify(["do", "not", "implement", "anything"])
        self.assertEqual(res["mode"], "report-only")
        self.assertFalse(res["naturalLanguageImplement"])

    def test_single_dash_implement_fails_closed(self):
        for flag in ("-implement", "-impl", "--impl", "--implment", "-report-only", "--audit-only"):
            with self.subTest(flag=flag):
                res = self.mod.classify([flag, "fix", "auth"])
                self.assertEqual(res["mode"], "report-only")
                self.assertIn(flag, res["suspiciousSafetyFlags"])

    def test_exact_implement_enables_implement_locally(self):
        res = self.mod.classify(["--implement"])
        self.assertEqual(res["mode"], "implement-locally")
        self.assertTrue(res["implementFlagExact"])

    def test_report_only_beats_implement(self):
        res = self.mod.classify(["--implement", "--report-only"])
        self.assertEqual(res["mode"], "report-only")

    def test_review_objects_are_not_edit_requests(self):
        for request in ("review this fix", "review the implementation", "audit patches",
                        "src/fix.ts", "explain how to fix this", "review the patch"):
            with self.subTest(request=request):
                self.assertEqual(self.mod.classify(request.split())["mode"], "report-only")

    def test_review_and_repair(self):
        for request in ("review and fix the bug", "please apply the patch", "implement changes"):
            with self.subTest(request=request):
                self.assertEqual(self.mod.classify(request.split())["mode"], "implement-locally")

    def test_natural_language_fix_enables_implement_locally(self):
        res = self.mod.classify(["fix", "src/auth.ts"])
        self.assertEqual(res["mode"], "implement-locally")
        self.assertEqual(res["scopedPath"], "src/auth.ts")


class FingerprintExtraTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load("fingerprint_run")
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_non_git_prunes_heavy_dirs(self):
        repo = self.root / "proj"
        repo.mkdir()
        (repo / "app.swift").write_text("struct A {}\n", encoding="utf-8")
        for d in ("node_modules", ".build", "DerivedData", "dist", ".next", ".venv"):
            sub = repo / d
            sub.mkdir()
            (sub / "junk.txt").write_text("x\n", encoding="utf-8")
        _, names, git_present = self.mod.dirty_digest(repo)
        self.assertFalse(git_present)
        self.assertEqual(names, ["app.swift"])

    def test_git_z_handles_spaces_and_unicode(self):
        repo = self.root / "gitproj"
        repo.mkdir()
        hooks = self.root / "hooks"
        hooks.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        for args in (
            ["config", "user.email", "t@example.invalid"],
            ["config", "user.name", "Test"],
            ["config", "commit.gpgsign", "false"],
            ["config", "core.hooksPath", str(hooks)],
        ):
            subprocess.run(["git", "-C", str(repo), *args], check=True)
        (repo / "base.txt").write_text("base\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "base.txt"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True)
        tricky = "caf\u00e9 notes with spaces.txt"
        (repo / tricky).write_text("hello\n", encoding="utf-8")
        _, names, git_present = self.mod.dirty_digest(repo)
        self.assertTrue(git_present)
        self.assertIn(tricky, names)

    def test_merge_json_combines_invocation_without_clobbering_repo(self):
        repo = self.root / "mergeproj"
        repo.mkdir()
        inv = self.root / "invocation.json"
        inv.write_text(
            json.dumps({
                "mode": "implement-locally",
                "depth": "quick",
                "scopedPath": "Sources/Auth",
                "repo": "/evil/override",
                "suspiciousSafetyFlags": [],
            }),
            encoding="utf-8",
        )
        out = self.root / "run-meta.json"
        argv = ["fingerprint_run.py", str(repo), "--merge-json", str(inv), "--out", str(out)]
        with patch.object(sys, "argv", argv):
            rc = self.mod.main()
        self.assertEqual(rc, 0)
        meta = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(meta["mode"], "implement-locally")
        self.assertEqual(meta["depth"], "quick")
        self.assertEqual(meta["scopedPath"], "Sources/Auth")
        self.assertEqual(meta["repo"], str(repo.resolve()))


class ValidateFindingsTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load("validate_findings")
        self.schema = json.loads(self.mod.SCHEMA.read_text(encoding="utf-8"))

    def _base_finding(self, **overrides):
        row = {
            "id": "F-1",
            "area": "auth",
            "severity": "must-fix",
            "evidenceType": "confirmed-static",
            "actorOrTrigger": "unauthenticated user",
            "case": "missing ownership check",
            "control": "session owner check",
            "resource": "UserRecord",
            "result": "can read other user record",
            "path": "GET /item -> id -> missing owner check -> UserRecord -> data leak",
            "command": None,
            "guard": "test_owner_check_rejects_other_user",
            "status": "fresh",
        }
        row.update(overrides)
        return row

    def test_valid_confirmed_static_passes(self):
        errs = self.mod.validate_document({"schemaVersion": 1, "findings": [self._base_finding()]}, self.schema)
        self.assertEqual(errs, [])

    def test_whitespace_only_fields_rejected(self):
        errs = self.mod.validate_document(
            {"schemaVersion": 1, "findings": [self._base_finding(area="   ", result="\t")]},
            self.schema,
        )
        self.assertTrue(any("area is empty" in e for e in errs))
        self.assertTrue(any("result is empty" in e for e in errs))

    def test_confirmed_bug_requires_non_empty_guard(self):
        for bad_guard in (None, "", "   "):
            with self.subTest(guard=bad_guard):
                errs = self.mod.validate_document(
                    {"schemaVersion": 1, "findings": [self._base_finding(guard=bad_guard)]},
                    self.schema,
                )
                self.assertTrue(any("needs guard" in e for e in errs))


class ValidateSkillTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load("validate_skill")

    def test_unquote_yaml_handles_quotes_and_escapes(self):
        fm = self.mod.parse_frontmatter('---\nname: demo\ndescription: "Hello \\"world\\""\n---\nbody\n')
        self.assertEqual(fm["name"], "demo")
        self.assertEqual(fm["description"], 'Hello "world"')

    def test_current_skill_passes_validate_skill(self):
        buf = io.StringIO()
        with patch.object(sys, "argv", ["validate_skill.py"]), redirect_stdout(buf):
            rc = self.mod.main()
        self.assertEqual(rc, 0, buf.getvalue())
        self.assertIn("PASS", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
