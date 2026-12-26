"""End-to-end native hooks. Run with one or more agent-hooks binary paths."""

import argparse
import json
import os
import statistics
import subprocess
import tempfile
import time
from pathlib import Path


def benchmark(binaries, root, check):
    env = dict(os.environ, TMPDIR=str(root), XDG_CACHE_HOME=str(root))
    for key in subprocess.check_output(
        ["git", "rev-parse", "--local-env-vars"], text=True
    ).splitlines():
        env.pop(key, None)
    repo = root / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", repo], check=True, env=env)
    (repo / "justfile").write_text("check-fast:\n    @true\n")
    src = repo / "src"
    src.mkdir()
    for i in range(10000):
        (src / f"file-{i}.ts").touch()

    def shell(command):
        return "guard-shell", {
            "tool_input": {"command": command},
            "model": "fixture",
            "hook_event_name": "PreToolUse",
        }

    cases = {
        "status": shell("git status"),
        "medium": shell(";".join(["true"] * 3000)),
        "long": shell(";".join(["true"] * 12000)),
        "search": shell("rg TODO src"),
        "batch": shell("; ".join(f"rg pattern{i} src" for i in range(8))),
        "glob": shell("rg -g '*.ts' TODO src"),
        "grep": (
            "deny-env-read",
            {
                "tool_name": "Grep",
                "hook_event_name": "PreToolUse",
                "tool_input": {"path": str(src), "pattern": "TODO"},
            },
        ),
        "budget": (
            "session-budget",
            {"session_id": "bench", "hook_event_name": "PostToolUse"},
        ),
        "lint": ("lint-dirty", {}),
        "stop": ("stop-check", {"session_id": "bench"}),
    }
    medians = {}
    print("median_ms", *binaries)
    for label, (hook, payload) in cases.items():
        data = json.dumps(dict(payload, cwd=str(repo))).encode()
        samples = {b: [] for b in binaries}
        for i in range(10):
            for b in binaries[:: 1 if i % 2 else -1]:
                start = time.perf_counter_ns()
                result = subprocess.run(
                    [b, hook],
                    input=data,
                    capture_output=True,
                    env=env,
                    check=True,
                    timeout=15,
                )
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if result.stdout.strip():
                    raise RuntimeError((label, result.stdout))
                if i:
                    samples[b].append(elapsed)
        medians[label] = [statistics.median(s) for s in samples.values()]
        print(label, *(round(ms, 3) for ms in medians[label]), flush=True)

    # Relative limits tolerate machine speed differences. Check the last candidate.
    if check:
        for large, small, limit in [("batch", "search", 2.5), ("long", "medium", 5)]:
            ratio = medians[large][-1] / medians[small][-1]
            if ratio > limit:
                raise SystemExit(
                    f"{large}/{small} scaled by {ratio:.1f}x (limit {limit}x)"
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", type=Path, nargs="*")
    parser.add_argument(
        "--check", action="store_true", help="check scaling of the last binary"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        benchmark(
            args.binaries or [Path.home() / ".agents/hooks/agent-hooks"],
            Path(tmp),
            args.check,
        )
