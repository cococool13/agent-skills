#!/usr/bin/env python3
"""Deterministic output checker for neon-writer against brief.md rules.

    python3 "$HOME/.agents/skills/neon-writer/scripts/check_neon_output.py" draft.txt [--max-chars 160] [--json]
    python3 "$HOME/.agents/skills/neon-writer/scripts/check_neon_output.py" --selftest

Checks:
- Banned words from ../brief.md (parsed dynamically with bundled fallback)
- [missing: ...] placeholder markers
- Optional --max-chars length cap
- Banned punctuation from brief.md (em/en dashes, semicolons, exclamation marks)

Exit code 1 if any issue is found, else 0. Zero external dependencies.
"""
import argparse
import json
import os
import re
import sys

FALLBACK_BANNED = [
    "elevate", "seamless", "unlock", "leverage", "streamline", "robust",
    "empower", "supercharge", "delve", "effortless", "game-changing",
    "cutting-edge", "journey", "crucial", "enhance", "foster", "vibrant",
    "showcase", "testament",
]


def load_banned_words():
    here = os.path.dirname(os.path.abspath(__file__))
    brief_path = os.path.join(here, "..", "brief.md")
    if os.path.isfile(brief_path):
        try:
            with open(brief_path, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if "Never use:" in line:
                        raw = line.split("Never use:", 1)[1].strip().rstrip(".")
                        words = [w.strip().lower() for w in raw.split(",") if w.strip()]
                        if words:
                            return words
        except OSError:
            pass
    return list(FALLBACK_BANNED)


def check_text(text, max_chars=None):
    issues = []

    # 1. [missing: ...] markers
    missing = re.findall(r"\[missing:[^\]]*\]", text, flags=re.I)
    if missing:
        issues.append({
            "rule": "missing-fact",
            "message": f"{len(missing)} unresolved [missing: ...] marker(s): {', '.join(missing[:5])}",
        })

    # 2. Banned words from brief.md
    banned = load_banned_words()
    found_banned = []
    for w in banned:
        if re.search(rf"\b{re.escape(w)}\b", text, flags=re.I):
            found_banned.append(w)
    if found_banned:
        issues.append({
            "rule": "banned-word",
            "message": "banned word(s) from brief.md: " + ", ".join(found_banned),
        })

    # 3. Character count cap
    stripped = text.strip()
    if max_chars is not None and len(stripped) > max_chars:
        issues.append({
            "rule": "max-chars",
            "message": f"{len(stripped)} chars exceeds --max-chars {max_chars}",
        })

    # 4. Banned punctuation from brief.md
    if re.search(r"\u2014|\u2013| -- ", text):
        issues.append({"rule": "dash", "message": "em/en dash found (brief.md forbids dashes)"})
    if ";" in text:
        issues.append({"rule": "semicolon", "message": "semicolon found (brief.md forbids semicolons)"})
    if re.search(r"!(?!=)", text):
        issues.append({"rule": "exclamation", "message": "exclamation mark found (brief.md forbids exclamation points)"})

    return {
        "chars": len(stripped),
        "issues": issues,
    }


def run_selftest():
    # 1. Loads banned words from brief.md
    bw = load_banned_words()
    assert "seamless" in bw and "delve" in bw and len(bw) >= 15, f"unexpected banned list: {bw}"

    # 2. Clean copy passes
    clean = check_text("Save your notes offline. Sync when you reconnect.", max_chars=60)
    assert not clean["issues"], f"expected clean pass, got: {clean['issues']}"

    # 3. Banned words detected
    bad_w = check_text("Experience a seamless journey with robust sync.")
    rules = {i["rule"] for i in bad_w["issues"]}
    assert "banned-word" in rules, f"missed banned words: {bad_w}"

    # 4. [missing: ...] marker detected
    bad_m = check_text("Starts at [missing: monthly price] per month.")
    assert any(i["rule"] == "missing-fact" for i in bad_m["issues"]), f"missed missing marker: {bad_m}"

    # 5. --max-chars enforced
    bad_len = check_text("A" * 50, max_chars=40)
    assert any(i["rule"] == "max-chars" for i in bad_len["issues"]), f"missed max-chars: {bad_len}"

    # 6. Punctuation enforced, != ignored
    bad_p = check_text("Fast sync\u2014try it now!")
    p_rules = {i["rule"] for i in bad_p["issues"]}
    assert "dash" in p_rules and "exclamation" in p_rules, f"missed punctuation: {bad_p}"
    ok_neq = check_text("Status != 200 retries once.")
    assert not ok_neq["issues"], f"!= should not fail: {ok_neq}"

    print("check_neon_output.py selftest: OK (6 checks passed)")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Check neon-writer output against brief.md rules.")
    ap.add_argument("file", nargs="?", help="File to check (reads stdin if omitted)")
    ap.add_argument("--max-chars", type=int, default=None, help="Maximum allowed character count")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-tests and exit")
    a = ap.parse_args()

    if a.selftest:
        sys.exit(run_selftest())

    if a.file:
        with open(a.file, encoding="utf-8", errors="ignore") as f:
            text = f.read()
    else:
        text = sys.stdin.read()
    res = check_text(text, max_chars=a.max_chars)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        if not res["issues"]:
            print(f"OK ({res['chars']} chars, 0 issues)")
        else:
            print(f"FAIL ({res['chars']} chars, {len(res['issues'])} issue(s)):")
            for i in res["issues"]:
                print(f"- [{i['rule']}] {i['message']}")
    sys.exit(1 if res["issues"] else 0)


if __name__ == "__main__":
    main()
