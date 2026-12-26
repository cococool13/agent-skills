#!/usr/bin/env python3
"""See what is unlanded and unreleased, then release a landed commit.

  ship.py               plan: read-only, one screen
  ship.py --everything  the same question for every project in ~/src, one line each
  ship.py --land        ci ship, release only the tree it checked, then clean up
  ship.py --landed      release what is on the remote main branch; apps go to testers only
  ship.py --resume      confirm and finish a release that stopped
  ship.py --submit      send the tested build to the stores
  ship.py --undo        put the site back to the version before this release
  ship.py --clean       remove branches and work folders that are already on main
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from ship_clean import clean_up
from ship_release import ENV, destination, is_store, release, undo_site
from ship_state import Blocked, Journal, git, is_secret, load_profile, locked, state_dir

TARGET_FILES = ('*wrangler*.json*', '*wrangler.toml', '*cloudflare.config.ts', '*project.pbxproj', '*app/build.gradle*',
                '*tauri.conf.json')
RELEASE_SCRIPTS = ('*scripts/release.*', '*scripts/deploy*', '*scripts/upload-*')
ACTIVE = 1800  # edited this recently: someone is still working on it
UNFINISHED = re.compile(r'\b(wip|draft|checkpoint|unfinished|do not merge)\b', re.I)
CI_COPY = Path.home() / '.local/state/ci/worktrees'
CODE = re.compile(r'\.(swift|kt|tsx?|jsx?|mjs|html|astro|svelte|vue|storekit)$')
NOT_PRODUCT = re.compile(r'(^|/)(tests?|__tests__|docs|node_modules|_archive|scripts|\.github|generated)/|\.(test|spec)\.|Tests?\.swift$', re.I)
MONEY = re.compile(r'stripe|revenue.?cat|storekit|paywall|checkout|pricing|\bprice|subscription|entitlement', re.I)
ENTRY = re.compile(r'sign.?up|checkout|pricing|\bprice', re.I)
WEB = re.compile(r'\.(html|astro|svelte|vue|tsx|jsx)$')


def ask(argv: list[str], cwd: Path, timeout=60) -> str | None:
    """Output of a read-only command, or None if it failed."""
    try:
        result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, errors='replace', timeout=timeout,
                                stdin=subprocess.DEVNULL, env=ENV)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def ago(seconds: float) -> str:
    for size, unit in ((86400, 'd'), (3600, 'h'), (60, 'min')):
        if seconds >= size:
            return f'{int(seconds // size)} {unit} ago'
    return 'just now'


def checkouts(repo: Path) -> list[dict]:
    """Every worktree except release copies and the nightly check's."""
    found, mine = [], state_dir(repo)
    for block in git(repo, 'worktree', 'list', '--porcelain').split('\n\n'):
        row = dict(line.partition(' ')[::2] for line in block.splitlines())
        path = Path(row.get('worktree', ''))
        if 'bare' in row or CI_COPY in path.parents or mine / 'prepared' in path.parents \
                or (path.name.startswith('validate-') and path.parent.resolve() == mine):
            continue
        found.append({'path': path, 'head': row['HEAD'], 'branch': row.get('branch', '').removeprefix('refs/heads/'),
                      'missing': not path.is_dir(), 'files': [], 'secret': []})
    return found


def edits(tree: dict) -> dict:
    if tree['missing']:
        return tree
    status = ask(['git', '--no-optional-locks', 'status', '--porcelain=v1', '-z', '-uall'], tree['path'])
    if status is None:
        raise Blocked(f"cannot check edits in {tree['path']}")
    listing = status.split('\0')
    names, skip = [], False
    for entry in listing:
        if skip or not entry:  # the second half of a rename
            skip = False
            continue
        skip = entry[0] in 'RC'
        names.append(entry[3:])
    tree['secret'] = [n for n in names if is_secret(n)]
    tree['files'] = [n for n in names if not is_secret(n)]
    times = [os.lstat(tree['path'] / n).st_mtime for n in names if os.path.lexists(tree['path'] / n)]
    tree['touched'] = max(times, default=0)
    return tree


def merged_already(repo: Path, base: str, tip: str) -> str:
    """'landed' when merging would change nothing, as after a squash merge; else 'clean' or 'conflict'."""
    result = subprocess.run(['git', '-C', str(repo), 'merge-tree', '--write-tree', '--name-only', base, tip],
                            capture_output=True, text=True)
    if result.returncode == 0 and result.stdout.split('\n', 1)[0] == git(repo, 'rev-parse', base + '^{tree}'):
        return 'landed'
    return 'conflict' if result.returncode else 'clean'


def pull_requests(repo: Path, state: str) -> list[dict]:
    fields = 'number,headRefOid' if state == 'merged' else 'number,headRefName,headRefOid,isDraft,statusCheckRollup,reviewDecision'
    try:
        rows = json.loads(ask(['gh', 'pr', 'list', '--state', state, '--limit', '200', '--json', fields], repo) or 'null')
    except ValueError:
        rows = None
    if rows is None and git(repo, 'remote', 'get-url', 'origin').startswith(('/', './', '../', 'file://')):
        return []  # local Git remote, no PR service
    if not isinstance(rows, list) or (state == 'open' and len(rows) >= 200):
        raise Blocked(f'cannot confirm {state} PRs; check GitHub access and pagination')
    return rows


def pr_note(pr: dict) -> str:
    results = {str(c.get('conclusion') or c.get('state') or 'PENDING').upper() for c in pr.get('statusCheckRollup') or []}
    checks = ('checks failing' if results & {'FAILURE', 'ERROR', 'TIMED_OUT', 'CANCELLED', 'ACTION_REQUIRED', 'STALE', 'STARTUP_FAILURE'}
              else 'checks running' if results - {'SUCCESS', 'SKIPPED', 'NEUTRAL'} else 'checks pass' if results else 'no checks')
    return f"PR #{pr['number']}{' draft' if pr['isDraft'] else ''}, {checks}"


def why_wait(row: dict, state: str, pr: dict | None, tree: dict | None, now: float, main: str) -> str:
    """Why a branch is not ready to land, or '' when it is finished work."""
    if tree and (tree['files'] or tree['secret']):
        return f"{len(tree['files']) + len(tree['secret'])} unsaved edit(s) in {tree['path']}"
    if state == 'conflict':
        return f'conflicts with {main}'
    if pr and pr.get('reviewDecision') in ('CHANGES_REQUESTED', 'REVIEW_REQUIRED'):
        return f"PR #{pr['number']}: {pr['reviewDecision'].lower().replace('_', ' ')}"
    if pr and (pr['isDraft'] or not pr_note(pr).endswith(('checks pass', 'no checks'))):
        return pr_note(pr)
    if UNFINISHED.search(row['subject']):
        return f"last commit says \"{row['subject'][:50]}\""
    return 'committed in the last 30 min' if tree and now - row['when'] < ACTIVE else ''


def sensitive(base: str, places: list[tuple[Path, str]]) -> dict:
    """Changed product files that touch money or signup, across everything unreleased."""
    hits: dict[str, set] = {'money': set(), 'entry': set(), 'web': set()}
    for cwd, tip in places:
        name = old_name = ''
        diff = ask(['git', 'diff', '-U0', '--no-color', '--no-ext-diff', f'{base}...{tip}' if tip else 'HEAD'], cwd)
        if diff is None:
            raise Blocked(f'cannot inspect release changes in {cwd}')
        for line in diff.splitlines():
            if line.startswith('--- a/'):
                old_name = line[6:]
            elif line.startswith('+++ '):
                name = old_name if line == '+++ /dev/null' else line[6:]
                if not CODE.search(name) or NOT_PRODUCT.search(name):
                    name = ''
                elif WEB.search(name):
                    hits['web'].add(name)
            elif name and line[:1] in '+-' and len(line) < 5000:
                if MONEY.search(line):
                    hits['money'].add(name)
                if ENTRY.search(line):
                    hits['entry'].add(name)
    return hits


def exposed(repo: Path, configs: list[str]) -> list[str]:
    """Private files in a Workers assets folder. Cloudflare publishes all of it unless .assetsignore says otherwise."""
    bad = []
    for name in configs:
        text = (repo / name).read_text(errors='replace') if (repo / name).is_file() else ''
        for folder in re.findall(r'"?assets"?\s*[\]:=]\s*\{?[^{}\[\]]*?"?directory"?\s*[:=]\s*"([^"]+)"', text):
            path = (repo / name).parent / folder
            if path.is_dir() and not (path / '.assetsignore').is_file():
                bad += [os.path.relpath(p, repo) for p in path.rglob('*') if is_secret(p.name) or p.name in ('_archive', 'AGENTS.md')]
    return bad


def brief(names, limit=5) -> str:
    names = sorted(set(names))
    return ', '.join(names[:limit]) + (f' and {len(names) - limit} more' if len(names) > limit else '')


def look(repo: Path, quick=False, *, cleaning=False) -> dict:
    """Everything the plan, the project list and the clean-up need to know. Changes nothing."""
    profile = load_profile(repo)
    remote, main = destination(repo, profile)
    with ThreadPoolExecutor(8) as pool:
        fetch = pool.submit(ask, ['git', 'fetch', '--quiet', '--prune', remote], repo)
        opened_prs = None if quick or cleaning else pool.submit(pull_requests, repo, 'open')
        trees = list(pool.map(edits, checkouts(repo)))
        if fetch.result() is None:
            raise Blocked(f'cannot fetch {remote}; local branches may be stale')
        base = git(repo, 'rev-parse', f'refs/remotes/{remote}/{main}')
        refs: dict[str, dict] = {}
        for line in git(repo, 'for-each-ref', '--no-merged', base, '--format=%(objectname)%09%(committerdate:unix)%09%(refname)%09%(subject)',
                        'refs/heads', f'refs/remotes/{remote}').splitlines():
            sha, when, ref, subject = line.split('\t', 3)
            row = refs.setdefault(sha, {'names': [], 'local': [], 'when': int(when), 'subject': subject})
            row['names'].append(ref.removeprefix('refs/heads/').removeprefix(f'refs/remotes/{remote}/'))
            if ref.startswith('refs/heads/'):
                row['local'].append(ref.removeprefix('refs/heads/'))
        for tree in trees:
            if not tree['branch'] and tree['head'] not in refs and ask(['git', 'merge-base', '--is-ancestor', tree['head'], base], repo) is None:
                when, subject = git(repo, 'log', '-1', '--format=%ct%x09%s', tree['head']).split('\t', 1)
                refs[tree['head']] = {'names': [f"detached at {tree['path']}"], 'local': [], 'when': int(when), 'subject': subject}
        if quick and refs and not cleaning:
            opened_prs = pool.submit(pull_requests, repo, 'open')
        merged_prs = pool.submit(pull_requests, repo, 'merged') if refs and not cleaning else None
        opened = opened_prs.result() if opened_prs else []
        merged = merged_prs.result() if merged_prs else []
        prs, done = {p['headRefOid']: p for p in opened}, {p['headRefOid'] for p in merged}
        states = dict(zip(refs, pool.map(lambda s: 'landed' if s in done else merged_already(repo, base, s), refs)))
    merged_refs = git(repo, 'for-each-ref', '--merged', base, '--format=%(objectname) %(refname:lstrip=2)', 'refs/heads')
    landed = {name: sha for sha in refs if states[sha] == 'landed' for name in refs[sha]['local']}
    for line in merged_refs.splitlines():
        sha, name = line.split(' ', 1)
        landed[name] = sha
    if cleaning:
        return {'main': main, 'landed': landed, 'trees': trees}
    bots = [p for p in prs.values() if re.match(r'(dependabot|renovate)/', p['headRefName'])]
    skip, now, ready, waiting = {p['headRefOid'] for p in bots}, time.time(), [], []
    for sha in sorted((s for s in refs if states[s] != 'landed' and s not in skip), key=lambda s: -refs[s]['when']):
        row, pr = refs[sha], prs.pop(sha, None)
        tree = next((t for t in trees if t['branch'] in row['local'] or t['head'] == sha), None)
        row.update(sha=sha, count=git(repo, 'rev-list', '--count', f'{base}..{sha}'), pr=pr,
                   why=why_wait(row, states[sha], pr, tree, now, main))
        (waiting if row['why'] else ready).append(row)
    old = Journal(repo).read()
    released = (old.get('landed') or old.get('validated_sha')) if old.get('phase') == 'complete' else old.get('previous')
    released = released or ''
    known = bool(released) and ask(['git', 'merge-base', '--is-ancestor', released, base], repo) is not None
    return {'repo': repo, 'profile': profile, 'remote': remote, 'main': main, 'base': base, 'tip': base, 'now': now,
            'trees': trees, 'ready': ready, 'waiting': waiting, 'strangers': [p for s, p in prs.items() if s not in skip], 'bots': bots,
            'landed': landed,
            'old': old, 'released': released, 'known': known,
            'unreleased': int(git(repo, 'rev-list', '--count', f'{released}..{base}')) if known else None,
            'steps': ([profile['deploy']] if profile and profile['deploy']['mode'] != 'none' else []) + profile.get('publish', []),
            'edited': [t for t in trees if t['files'] or t['secret']]}


def step_names(rows: list[dict]) -> list[str]:
    return [r.get('name', 'deploy' if 'mode' in r else r['argv'][0]) for r in rows]


def plan(repo: Path) -> list[str]:
    s = look(repo)
    old, base, now, steps = s['old'], s['base'], s['now'], s['steps']
    lines = [f"{repo.name}: {s['remote']}/{s['main']} {s['tip'][:8]}", 'READY TO LAND']
    for row in s['ready']:
        lines.append(f"  {' = '.join(dict.fromkeys(row['names']))} {row['sha'][:8]}: {row['count']} commit(s), {ago(now - row['when'])}"
                     + (f", {pr_note(row['pr'])}" if row['pr'] else ''))
    if len(lines) == 2:
        lines.append('  nothing')
    if s['edited']:
        lines.append('UNSAVED EDITS (land only the ones this chat made)')
        for tree in s['edited']:
            note = f"; leave out {brief(tree['secret'])}" if tree['secret'] else ''
            lines.append(f"  {len(tree['files'])} uncommitted file(s), {tree['branch'] or 'detached ' + tree['head'][:8]}, "
                         f"{tree['path']}, edited {ago(now - tree['touched']) if tree['touched'] else 'unknown'}{note}")
    if s['waiting'] or s['bots'] or s['strangers']:
        lines.append('LEAVE BEHIND, and say so')
        lines += [f"  {row['names'][0]}: {row['why']}, {ago(now - row['when'])}" for row in s['waiting'][:12]]
        if len(s['waiting']) > 12:
            lines.append(f"  and {len(s['waiting']) - 12} more")
        lines += [f"  {pr['headRefName']} {pr['headRefOid'][:8]}: {pr_note(pr)} (unfetched or fork)" for pr in s['strangers']]
        if s['bots']:
            lines.append('  dependency bumps: ' + ', '.join(f"#{p['number']}" for p in s['bots']))

    lines.append('TO RELEASE')
    found = [n for n in git(repo, 'ls-files', '--', *TARGET_FILES, *(() if steps else RELEASE_SCRIPTS)).splitlines()
             if not re.search(r'(^|/)(_archive|node_modules|tests?)/', n)]
    released, known, unreleased = s['released'], s['known'], s['unreleased']
    if steps:
        later = [r for r in s['profile']['publish'] if is_store(r)]
        now_rows = [r for r in steps if r not in later]
        lines.append('  ship.toml: ' + (' -> '.join(step_names(now_rows)) or 'nothing before the stores'))
        if later:
            lines.append('  only on "submit it": ' + ', '.join(step_names(later)))
        lines.append(f"  {unreleased} commit(s) landed since the last release {released[:8]}" if known else '  no earlier release recorded')
    else:
        lines.append('  no ship.toml. If this project deploys or publishes, add one (references/profile.md)' if found else '  source only: landing is the release')
    if any('upload-production' in r['argv'] for r in steps) and not any('upload-internal' in r['argv'] for r in steps):
        lines.append('  Google Play internal missing from ship.toml; check the tested bundle (references/native.md)')
    if s['profile'].get('external_targets'):
        lines.append('  by hand, outside ship.toml: ' + ', '.join(s['profile']['external_targets']))
    if found:
        lines.append('  targets in the repo, check each is covered: ' + brief(found, 8))
    stuck = [f"{k} {'unconfirmed' if v.get('status') == 'uncertain' else 'done, not verified'}"
             for k, v in old.get('operations', {}).items() if not v.get('verified')]
    if old.get('phase') == 'complete' and old.get('waiting'):
        lines.append('  waiting for submission: ' + ', '.join(old['waiting']))
    if old and old.get('phase') != 'complete':
        what = 'UNDONE' if old.get('phase') == 'undone' else 'STOPPED'
        lines.append(f"  {what} release of {old.get('landed', '?')[:8]}: {', '.join(stuck) or 'no step started'}. {old.get('blocker', '')}".rstrip())

    places = [(t['path'], '') for t in s['trees'] if t['files']] + [(repo, r['sha']) for r in s['ready']]
    if unreleased:
        places.append((repo, base))
    hits, needs = sensitive(released if known else base, places), []
    if hits['entry'] and hits['web']:
        needs.append('first-visitor test (references/site-test.md): ' + brief(map(os.path.basename, hits['entry']), 3))
    if hits['money']:
        needs.append('price check (references/stack-check.md): ' + brief(map(os.path.basename, hits['money']), 3))
    if files := exposed(repo, [n for n in found if 'wrangler' in n]):
        needs.append('an .assetsignore, or this goes public: ' + brief(files))
    if needs:
        lines += ['BEFORE RELEASE', *('  ' + n for n in needs)]

    if s['landed'].keys() - {s['main'], s['trees'][0]['branch']}:
        lines.append('AFTER RELEASE: ship.py --clean')
    if old.get('phase') == 'undone' and old.get('landed') == s['tip']:
        step = 'land a fix first; this release was undone'
    elif old.get('phase') in ('validating', 'releasing') and old.get('landed') == s['tip']:
        step = 'submission in progress; resume only for a submit request' if old.get('submitting') else 'ship.py --resume'
    elif s['ready'] or any(t['files'] for t in s['edited']):
        step = ('commit this chat\'s edits, then ' if any(t['files'] for t in s['edited']) else '') \
            + ('ship.py --land (unsaved edits stay behind)' if steps else 'ci ship, then ship.py --clean')
    elif steps and unreleased != 0:
        step = 'ship.py --landed ' + s['tip']
    else:
        step = 'nothing to ship' + (f"; {released[:8]} is the last release" if known else '')
    return [*lines, 'NEXT: ' + step]


def everything(root: Path) -> list[str]:
    """One line for each of Cohen's projects that has something to ship."""
    owner = (ask(['gh', 'api', 'user', '--jq', '.login'], root) or '').strip().lower()
    if not owner:
        raise Blocked('cannot identify the GitHub account')
    repos = [d.parent for d in sorted(root.glob('*/.git')) if d.is_dir()]

    def line(repo: Path) -> tuple[int, str]:
        origin = ask(['git', 'remote', 'get-url', 'origin'], repo) or ''
        if not re.search(rf'[:/]{re.escape(owner)}/', origin.lower()):
            return -1, ''
        try:
            s = look(repo, quick=True)
        except (Blocked, OSError, ValueError, subprocess.SubprocessError) as exc:
            return 2, f'  {repo.name}: could not check ({exc})'
        out, left = [], []
        if s['ready']:
            names = [r['names'][0] for r in s['ready']]
            out.append(f'land {brief(names, 3)}')
        left += [f"#{p['number']} (unfetched or fork)" for p in s['strangers']]
        if s['steps'] and not s['old']:
            left.append('no release record; check what is live')
        if s['steps'] and s['unreleased'] and s['old'].get('phase') == 'complete':
            subject = git(repo, 'log', '-1', '--format=%s', s['base'])
            out.append(f"release {s['unreleased']} landed commit(s), last \"{subject[:50]}\"")
        if s['old'].get('phase') == 'undone':
            (left if s['tip'] == s['old'].get('landed') else out).append('release undone; check for a fix')
        elif s['old'].get('phase') not in ('complete', None) and s['steps']:
            out.append(f"finish the stopped release of {s['old'].get('landed', '?')[:8]}")
        if count := sum(len(t['files']) for t in s['edited']):
            left.append(f'{count} unsaved file(s)')
        left += [f"{r['names'][0]} ({r['why']})" for r in s['waiting'][:2]]
        if len(s['waiting']) > 2:
            left.append(f"{len(s['waiting']) - 2} more branches")
        if out:
            return 0, f"  {repo.name}: {'; '.join(out)}" + (f". Leaves {', '.join(left)}" if left else '')
        return (1, f"  {repo.name}: {', '.join(left)}") if left else (3, repo.name)

    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(line, repos))
    titles = ('READY TO SHIP', 'UNFINISHED, leave these', 'COULD NOT CHECK')
    lines = [part for n, title in enumerate(titles) if (group := [t for k, t in rows if k == n]) for part in (title, *group)]
    quiet = [t for k, t in rows if k == 3]
    return [*lines, f"NOTHING TO SHIP: {len(quiet)} other project(s)"]


def tidy(repo: Path, say):
    # No other local branch, no possible cleanup. Avoid a fetch and a system-wide lsof.
    if git(repo, 'for-each-ref', '--format=%(refname)', 'refs/heads') == 'refs/heads/main':
        say('  nothing to remove')
        return
    s = look(repo, cleaning=True)
    if not clean_up(s['trees'][0]['path'], s['main'], s['landed'], s['trees'], say):
        say('  nothing to remove')


def main() -> int:
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--prepare', metavar='SHA', help='CI only: check and save a Worker build without releasing')
    mode.add_argument('--landed', metavar='SHA', nargs='?', const='', help='release this landed commit (default: remote main)')
    for name in ('land', 'resume', 'submit', 'undo', 'clean', 'everything'):
        mode.add_argument('--' + name, action='store_true')
    parser.add_argument('--supersede', action='store_true',
                        help='run the unconfirmed step again: the provider shows it never went out')
    # Older notes call the plan `--all --plan-only`. It is the default now.
    parser.add_argument('--all', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--plan-only', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    releasing = args.land or args.resume or args.submit or args.landed is not None
    if args.supersede and args.landed is None:
        parser.error('--supersede goes with --landed')
    if args.plan_only and (args.prepare or releasing or args.undo or args.clean):
        parser.error('--plan-only does not release; run ship.py alone for the plan')
    if args.landed and not re.fullmatch(r'[0-9a-f]{40}', args.landed):
        parser.error('--landed takes a full 40-character SHA, or nothing for the remote main branch')
    say = lambda text: print(text, flush=True)
    try:
        if args.everything:
            say('\n'.join(everything(Path.home() / 'src')))
            return 0
        top = ask(['git', 'rev-parse', '--show-toplevel'], Path.cwd())
        if not top:
            raise Blocked('not in a Git repository')
        repo = Path(top.strip())
        if args.prepare is not None:
            from ship_build import prepare
            try:
                print(json.dumps(prepare(repo, args.prepare)))
                return 0
            except (Blocked, OSError, ValueError, subprocess.SubprocessError) as exc:
                print(f'CI preparation failed: {exc}', file=sys.stderr)
                return 1
        if releasing:
            code = release(repo, args.landed or '', args.resume, args.supersede, say, args.submit, land=args.land)
            if args.land:
                try:
                    tidy(repo, say)
                except (Blocked, OSError, subprocess.SubprocessError) as exc:
                    say(f'  released, but not cleaned up: {exc}')
            return code
        if args.undo:
            with locked(repo):
                journal = Journal(repo)
                journal.read()
                undo_site(journal, say)
            return 0
        if args.clean:
            tidy(repo, say)
            return 0
        say('\n'.join(plan(repo)))
        return 0
    except Blocked as exc:
        say(f'BLOCKED: {exc}')
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        say(f'BLOCKED: {type(exc).__name__}. Nothing was retried; run ship.py to see where it stands')
    return 1


if __name__ == '__main__':
    sys.exit(main())
