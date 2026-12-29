"""Run independent ship tests in separate interpreters so process-wide patches stay local."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item.id()


def run(names):
    return subprocess.run([sys.executable, "-m", "unittest", "-v", *names], capture_output=True)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parents[1] / "skills/ship/scripts")
    suite = unittest.defaultTestLoader.discover(".", pattern="test_*.py")
    names = list(cases(suite))
    if not names or unittest.defaultTestLoader.errors:
        sys.exit("\n".join(map(str, unittest.defaultTestLoader.errors)) or "No ship tests discovered")
    workers = min(8, len(names))
    with tempfile.TemporaryDirectory() as tools:
        # Bypass Apple's Git launcher without shadowing Python or other tools with Xcode's.
        if sys.platform == "darwin" and shutil.which("git") == "/usr/bin/git":
            git = subprocess.check_output(["xcrun", "--find", "git"], text=True).strip()
            (Path(tools) / "git").symlink_to(git)
            os.environ["PATH"] = tools + os.pathsep + os.environ["PATH"]
        with ThreadPoolExecutor(workers) as pool:
            results = list(pool.map(run, (names[i::workers] for i in range(workers))))
    for result in results:
        sys.stdout.buffer.write(result.stdout)
        sys.stderr.buffer.write(result.stderr)
    sys.exit(any(result.returncode for result in results))
