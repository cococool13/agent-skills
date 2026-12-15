"""Discover check candidates and run reviewed commands without a shell."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import time


def discover(repo: Path) -> list[str]:
    """Candidates only: project instructions decide which checks are required."""
    cmds: list[str] = []
    if (repo / 'ci.toml').is_file():
        cmds.append('ci check')
    for jf in ('justfile', 'Justfile', '.justfile'):
        path = repo / jf
        if path.is_file():
            text = path.read_text(errors='ignore')
            if re.search(r'^check(?:\s+[^:=]*)?\s*:', text, re.M):
                cmds.append('just check')
            break
    try:
        package = json.loads((repo / 'package.json').read_text())
        scripts = package.get('scripts', {})
        if isinstance(scripts, dict):
            manager = next((pm for lock, pm in (
                ('pnpm-lock.yaml', 'pnpm'), ('bun.lock', 'bun'), ('bun.lockb', 'bun'),
                ('yarn.lock', 'yarn'),
            ) if (repo / lock).exists()), 'npm')
            # Pick one spelling per check to avoid running aliases twice.
            groups = [('typecheck', 'type-check', 'check:types'), ('lint',),
                      ('format:check', 'check:format'), ('test:ci', 'test'), ('build',)]
            cmds.extend(f'{manager} run {name}' for group in groups
                        if (name := next((n for n in group if n in scripts), '')))
    except (OSError, ValueError, AttributeError):
        pass
    if (repo / 'pyproject.toml').is_file():
        cmds.append('python3 -m pytest -q')
    if (repo / 'Cargo.toml').is_file():
        cmds.extend(['cargo clippy --all-targets', 'cargo test'])
    if (repo / 'go.mod').is_file():
        cmds.extend(['go vet ./...', 'go test ./...'])
    if (repo / 'Package.swift').is_file():
        cmds.append('swift test')
    makefile = repo / 'Makefile'
    if makefile.is_file():
        text = makefile.read_text(errors='ignore')
        for target in ('check', 'lint', 'test'):
            if re.search(rf'^{target}\s*:', text, re.M):
                cmds.append(f'make {target}')
    return list(dict.fromkeys(cmds))


def execute(repo: Path, commands: list[str] | list[tuple[str, ...]], timeout: int) -> tuple[list[dict], str]:
    results = []
    for command in dict.fromkeys(commands):
        started = time.monotonic()
        item = {'command': command}
        try:
            if isinstance(command, tuple):
                argv = list(command)
                item['command'] = shlex.join(argv)
            else:
                lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|<>()')
                lexer.whitespace_split = True
                lexer.commenters = ''
                argv = list(lexer)
                if not argv or any(a and all(c in ';&|<>()' for c in a) for a in argv):
                    raise ValueError('empty check or shell syntax')
            # Output can include sensitive application diagnostics. Return verdicts only.
            with subprocess.Popen(argv, cwd=repo, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  start_new_session=True) as process:
                try:
                    code = process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    # Package managers spawn children; stop the whole check group.
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
                    raise
            item.update(status='passed' if code == 0 else 'failed', exit_code=code)
        except subprocess.TimeoutExpired:
            item['status'] = 'timed_out'
        except (OSError, ValueError):
            item['status'] = 'could_not_run'
        item['seconds'] = round(time.monotonic() - started, 2)
        results.append(item)
        if item['status'] != 'passed':
            return results, 'check failed; run the reported command directly for diagnostics'
    return results, ''
