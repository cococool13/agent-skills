"""Remove branches and work folders whose work is already on main. Keep anything that might matter."""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import time

from ship_state import Blocked, git, is_secret, state_dir

IDLE = 86400  # a work folder used in the last day may belong to a running agent
REBUILDS = re.compile(r'(^|/)(node_modules|dist|build|target|out|\.build|DerivedData|coverage|__pycache__|\.venv|\.astro|\.next|'
                      r'\.wrangler|\.cloudflare|\.turbo|\.gradle|\.swiftpm|\.pytest_cache|\.ruff_cache|test-results|playwright-report|'
                      r'[^/]+\.(xcodeproj|xcuserdata|tsbuildinfo|log|pyc)|\.DS_Store|next-env\.d\.ts|worker-configuration\.d\.ts)(/|$)')


def busy_folders() -> list[Path]:
    """Folders that a running program is working in."""
    result = subprocess.run(['lsof', '-w', '-a', '-d', 'cwd', '-Fn'], capture_output=True, text=True)
    if result.returncode or not result.stdout:
        raise Blocked('cannot tell which work folders are in use')
    return [Path(line[1:]) for line in result.stdout.splitlines() if line.startswith('n/')]


def keep_reason(tree: dict, repo: Path, busy: list[Path]) -> str:
    """Why this merged work folder must stay, or ''."""
    path = tree['path']
    if '.slots' in path.parts:
        return 'a shared slot'
    if tree['files'] or tree['secret']:
        return 'has unsaved edits'
    if any(b == path or path in b.parents for b in busy):
        return 'in use'
    log = Path(git(path, 'rev-parse', '--path-format=absolute', '--git-path', 'logs/HEAD'))
    if log.exists() and time.time() - log.stat().st_mtime < IDLE:
        return 'used in the last day'
    status = subprocess.run(['git', '--no-optional-locks', '-C', str(path), 'status', '--porcelain', '--ignored', '-z'],
                             capture_output=True, text=True, errors='replace')
    if status.returncode:
        return 'cannot check ignored files'
    listing = status.stdout.split('\0')
    for name in (entry[3:] for entry in listing if entry.startswith('!! ')):
        there, here = repo / name, path / name
        same = here.is_file() and there.is_file() and here.read_bytes() == there.read_bytes()
        if not same and not here.is_symlink() and (is_secret(name) or not REBUILDS.search(name)):
            return f'holds a file Git ignores: {name}'
    return ''


def clean_up(repo: Path, main: str, landed: dict[str, str], trees: list[dict], say, do=True) -> int:
    """`landed` are local branches already on main. Every removed branch's commit is written down first."""
    candidates = landed.keys() - {main, trees[0]['branch']}
    if not candidates:
        return 0
    removed = []
    where = {t['branch']: t for t in trees if t['branch']}
    busy = busy_folders() if candidates & where.keys() else []
    record_dir = state_dir(repo)
    for branch in sorted(candidates):
        tree = where.get(branch)
        if tree and not tree['missing'] and (why := keep_reason(tree, repo, busy)):
            say(f'  kept {branch}: {why} ({tree["path"]})')
            continue
        if do:
            sha = git(repo, 'rev-parse', 'refs/heads/' + branch)
            if sha != landed[branch] or (tree and tree['head'] != sha):
                say(f'  kept {branch}: changed since inspection')
                continue
            record_dir.mkdir(mode=0o700, exist_ok=True)
            with (record_dir / 'removed-branches.txt').open('a') as record:
                record.write(f'{time.strftime("%Y-%m-%d")} {sha} {branch}\n')
            if tree:
                gone = subprocess.run(['git', '-C', str(repo), 'worktree', *(('prune',) if tree['missing'] else ('remove', str(tree['path'])))],
                                      capture_output=True)
                if gone.returncode:
                    say(f'  kept {branch}: Git would not remove {tree["path"]}')
                    continue
            if subprocess.run(['git', '-C', str(repo), 'branch', '-D', branch], capture_output=True).returncode:
                continue
        removed.append(branch)
    if removed:
        say(f"  {'removed' if do else 'would remove'} {len(removed)} merged branch(es): {', '.join(removed)}")
    return len(removed)
