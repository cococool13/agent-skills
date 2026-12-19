#!/usr/bin/env python3
"""Before/after benchmarks and regression tests for human-writing lint.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))
import lint  # noqa: E402


BENCHMARKS = {
    "email_webhook": {
        "channel": "email",
        "raw_ai": (
            "Subject: Following up on our Stripe webhook reliability investigation\n\n"
            "I hope this email finds you well! I wanted to reach out regarding the Stripe webhook issue "
            "you flagged yesterday. After conducting a thorough investigation, it's not just a timeout problem, "
            "it's a retry storm caused by our 502 responses, seamlessly underscoring the need for idempotency keys. "
            "Please don't hesitate to let me know if you'd like to hop on a quick call!"
        ),
        "stiff_anti_ai": (
            "Subject: Stripe webhook bug\n\n"
            "We checked the Stripe webhook logs after your note on Tuesday. "
            "We found that our 502 responses triggered a Stripe retry storm. "
            "We do not check idempotency keys on the webhook endpoint today. "
            "It is clear that we cannot ship without adding that key check. "
            "We are going to push the fix before three o'clock this afternoon. "
            "You are welcome to review the pull request before we deploy it."
        ),
        "human": (
            "Subject: Stripe webhook fix\n\n"
            "Found the webhook bug from yesterday: our 502s triggered a Stripe retry storm because we weren't "
            "checking idempotency keys. I'll ship the fix by 3pm, or grab 15 minutes before then if you want "
            "to look at the diff first."
        ),
    },
    "x_ci_speed": {
        "channel": "x",
        "raw_ai": (
            "Here's the thing about shipping fast: it's not about working harder. It's about removing friction.\n\n"
            "No fluff. No noise. Just speed.\n\n"
            "When your CI takes 18 minutes, you stop running tests, thereby undermining team velocity and "
            "underscoring the importance of developer experience. Let that sink in. #devops #shipping"
        ),
        "stiff_anti_ai": (
            "Slow CI pipelines hurt engineering velocity across the entire product team. "
            "When tests take 18 minutes, engineers stop running them before pushing code. "
            "They do not catch simple bugs early in the local development loop. "
            "They batch risky changes into large pull requests that are hard to review. "
            "We cannot fix that habit with another checklist or review policy. "
            "It is much better to cut CI down to ninety seconds instead."
        ),
        "human": (
            "An 18-minute CI pipeline costs way more than 18 minutes. "
            "It trains everyone to skip local tests, batch risky edits into giant PRs, and pray on merge.\n\n"
            "Cutting ours to 90 seconds caught more bugs than every code-review checklist we ever wrote."
        ),
    },
    "essay_postgres": {
        "channel": "essay",
        "raw_ai": (
            "In today's rapidly evolving software landscape, choosing the right database serves as a pivotal "
            "decision that underscores long-term scalability. While Postgres offers robust relational guarantees, "
            "it also introduces operational complexity, highlighting the importance of thoughtful architecture. "
            "At its core, teams must balance performance, reliability, and maintainability."
        ),
        "stiff_anti_ai": (
            "Choosing a database is an important decision for every early software team. "
            "Most founders spend several weeks comparing different storage engines and cloud vendors. "
            "They do not realize that almost all of them pick Postgres later. "
            "It is true that Postgres requires some operational tuning as traffic grows. "
            "You will have to learn how vacuuming and connection pooling work eventually. "
            "That usually happens around the time you can hire a backend engineer."
        ),
        "human": (
            "Almost every early-stage team that agonizes over database choice ends up in the same place two years later: "
            "wishing they'd just picked Postgres on day one and spent the saved month talking to users. "
            "That's most of the story.\n\n"
            "Yes, you'll eventually have to learn how vacuuming and connection pooling work (probably right around "
            "the time you can afford someone who actually enjoys that)."
        ),
    },
}


class HumanWritingBenchmarkTests(unittest.TestCase):
    def test_raw_ai_always_triggers_multiple_strong_tells(self) -> None:
        for name, case in BENCHMARKS.items():
            res = lint.lint_text(case["raw_ai"], channel=case["channel"])
            strong = [f["rule"] for f in res["findings"] if f["severity"] == lint.S]
            self.assertGreaterEqual(len(strong), 3, f"{name} raw_ai should trigger >=3 strong tells, got {strong}")

    def test_stiff_anti_ai_triggers_stiffness_diagnostics(self) -> None:
        for name, case in BENCHMARKS.items():
            res = lint.lint_text(case["stiff_anti_ai"], channel=case["channel"])
            rules = {f["rule"] for f in res["findings"]}
            self.assertTrue(
                {"metronome-rhythm", "no-contractions"} & rules,
                f"{name} stiff_anti_ai escaped stiffness checks: {rules}",
            )

    def test_human_rewrites_pass_with_zero_strong_tells_and_healthy_rhythm(self) -> None:
        for name, case in BENCHMARKS.items():
            res = lint.lint_text(case["human"], channel=case["channel"])
            strong = [f for f in res["findings"] if f["severity"] == lint.S]
            self.assertEqual(strong, [], f"{name} human rewrite had strong tells: {strong}")
            self.assertNotIn("metronome-rhythm", {f["rule"] for f in res["findings"]}, name)
            self.assertNotIn("no-contractions", {f["rule"] for f in res["findings"]}, name)

    def test_voice_dna_cli_profile_and_match_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            s1 = Path(tmp) / "s1.txt"
            s2 = Path(tmp) / "s2.txt"
            prof_path = Path(tmp) / "voice.json"
            draft_path = Path(tmp) / "draft.txt"

            s1.write_text(
                "I don't buy most productivity advice—half of it is just procrastination in a nicer font. "
                "When I cut my morning checklist from nine items to two, I actually shipped before lunch. "
                "Nobody cares how clean your Notion board is.",
                encoding="utf-8",
            )
            s2.write_text(
                "If a script takes 40 lines in Python and needs zero dependencies, don't pull in a framework. "
                "You'll thank yourself six months later—especially when you have to debug it at midnight. "
                "Keep the moving parts small.",
                encoding="utf-8",
            )
            draft_path.write_text(
                "We don't need another dashboard—just put the error count in the terminal and move on.",
                encoding="utf-8",
            )

            p1 = subprocess.run(
                [sys.executable, str(SKILL_DIR / "lint.py"), "--profile", str(s1), str(s2), "--out", str(prof_path)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(p1.returncode, 0)
            prof = json.loads(prof_path.read_text(encoding="utf-8"))
            self.assertEqual(prof["sample_count"], 2)
            self.assertGreater(prof["em_dash_per_1k"], 1.5)

            p2 = subprocess.run(
                [sys.executable, str(SKILL_DIR / "lint.py"), str(draft_path), "--match-profile", str(prof_path), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
            out = json.loads(p2.stdout)
            self.assertNotIn("dash", {f["rule"] for f in out["findings"]})

    def test_casual_honestly_inside_sentence_not_flagged(self) -> None:
        text = "I honestly don't know if we'll hit Friday yet, but I'll ping you once tests finish."
        res = lint.lint_text(text, channel="dm")
        self.assertEqual(res["findings"], [])

    def test_genuine_technical_contrast_not_false_flagged(self) -> None:
        # "isn't X; it's Y" is a tell, but plain factual correction stays clean
        text = "The worker timed out after 30s because the queue was locked, so we bumped the lock TTL."
        res = lint.lint_text(text, channel="email")
        self.assertEqual(res["findings"], [])

    def test_subtle_ai_essay_caught_while_natural_essay_and_cohen_dm_stay_clean(self) -> None:
        subtle_ai = (
            "In an era where software teams ship faster than ever, documentation often falls behind. "
            "While automated tools can generate API references, they also struggle to capture architectural intent. "
            "Ultimately, the best teams treat writing as a core engineering discipline."
        )
        r_ai = lint.lint_text(subtle_ai, channel="essay")
        rules_ai = {f["rule"] for f in r_ai["findings"]}
        self.assertTrue({"run-up", "symmetric-hedge", "filler-transition"}.issubset(rules_ai), rules_ai)

        natural_essay = (
            "Startups usually die for boring reasons. You run out of money, or your cofounders stop talking to each other, "
            "or you spend nine months building something nobody asked for because it felt safer than calling ten customers. "
            "The weird part is how obvious the mistake looks six months later (and how invisible it feels while you're making it). "
            "If you're stuck, talk to five users who churned last week."
        )
        self.assertEqual(lint.lint_text(natural_essay, channel="essay")["findings"], [])

        cohen_dm = "also I think we should just ship the simple version first, that being said let's check the webhook logs before merging"
        self.assertEqual(lint.lint_text(cohen_dm, channel="dm")["findings"], [])


if __name__ == "__main__":
    unittest.main()
