#!/usr/bin/env python3
"""Cross-client CLI fallback for neon-writer when MCP generate_content is unavailable.

    python3 "$HOME/.agents/skills/neon-writer/scripts/neon_draft.py" --prompt-file request.txt [--thinking MEDIUM|LOW]

Uses `gemini-api` CLI if installed, otherwise calls the Gemini REST API via `GEMINI_API_KEY`.
Never prints API keys. Exits 2 when no backend is configured so the host agent can fall back immediately.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

MODEL = "gemini-4-neon"


def load_brief():
    here = os.path.dirname(os.path.abspath(__file__))
    brief_path = os.path.join(here, "..", "brief.md")
    with open(brief_path, encoding="utf-8") as f:
        return f.read()


def call_gemini_api_cli(brief, prompt):
    cli = shutil.which("gemini-api")
    if not cli:
        return None
    cmd = [cli, "generate", "--model", MODEL, "--stream=false", "--system", brief, "--stdin"]
    try:
        res = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip()
    return None


def call_rest(brief, prompt, thinking_level):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": brief}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"thinkingConfig": {"thinkingLevel": thinking_level}},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.stderr.write(f"Neon REST error: HTTP {e.code}\n")
        return ""
    except Exception as e:
        sys.stderr.write(f"Neon REST error: {type(e).__name__}\n")
        return ""

    candidates = data.get("candidates") or []
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    texts = [p.get("text", "") for p in parts if not p.get("thought") and p.get("text")]
    return "".join(texts).strip()


def main():
    ap = argparse.ArgumentParser(description="Call Gemini 4 Neon via CLI or REST fallback.")
    ap.add_argument("--prompt-file", help="File containing the prompt (reads stdin if omitted)")
    ap.add_argument("--thinking", choices=["LOW", "MEDIUM"], default="MEDIUM")
    a = ap.parse_args()

    if a.prompt_file:
        with open(a.prompt_file, encoding="utf-8") as f:
            prompt = f.read()
    else:
        prompt = sys.stdin.read()
    brief = load_brief()

    out = call_gemini_api_cli(brief, prompt)
    if out:
        print(out)
        sys.exit(0)

    out = call_rest(brief, prompt, a.thinking)
    if out is None:
        sys.stderr.write("No Neon CLI or GEMINI_API_KEY configured. Fall back to human-writing + brief.md.\n")
        sys.exit(2)
    if not out:
        sys.exit(1)
    print(out)


if __name__ == "__main__":
    main()
