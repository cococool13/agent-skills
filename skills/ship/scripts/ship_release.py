"""Check one landed commit, run each release step once, and prove every step.

A step's intent is saved before it runs, so an interrupted upload or deploy is confirmed, never repeated.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import time
import urllib.error
import urllib.request
import uuid

from ship_undo import live, site_of, undo
from ship_state import Blocked, Journal, contained, git, is_secret, load_profile, locked, state_dir

# After a step succeeds, its provider may need time to show the new version.
SETTLE_SECONDS = 600
PAGE_SECONDS = 60  # a broken page is undone after this long
SLOTS = Path.home() / '.local/state/ship'  # two releases build at once on this Mac
ENV = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
IDENTITY = ('deployment', 'version', 'build', 'id', 'sha256', 'track')


def execute(argv: list[str], cwd: Path, timeout: int, log: Path) -> str:
    """Run without a shell. Output goes to a private log, because it can hold secrets."""
    log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(log, os.O_CREAT | os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as out:
        print('$', shlex.join(argv), file=out, flush=True)
        try:
            process = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out,
                                       stderr=subprocess.STDOUT, start_new_session=True, env=ENV)
        except OSError:
            return 'could not run'
        try:
            code = process.wait(timeout=timeout)
        except BaseException as exc:
            # Package managers spawn children; stop the whole group.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            if isinstance(exc, subprocess.TimeoutExpired):
                return 'timed out'
            raise
    return 'passed' if code == 0 else f'failed (exit {code})'


def read_json(argv: list[str], cwd: Path, timeout=60):
    try:
        result = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                timeout=timeout, env=ENV)
        if result.returncode:
            raise Blocked('its verify command failed')
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        raise Blocked('its verify command gave no usable JSON')


def substitute(argv: list[str], journal: Journal) -> list[str]:
    values = {'{helper}': str(Path(__file__).resolve().parent), '{sha}': journal.data['sha'],
              '{run_id}': journal.data['run_id']}
    for key, value in values.items():
        argv = [a.replace(key, value) for a in argv]
    return argv


def log_path(checkout: Path, journal: Journal, name: str) -> Path:
    return state_dir(checkout) / 'logs' / f"{journal.data['run_id']}-{name}.log"


def artifact_digests(checkout: Path, names: list[str]) -> dict:
    checkout, digests = checkout.resolve(), {}
    for name in names:
        root = contained(checkout, name)
        if (checkout / name).is_symlink():
            raise Blocked('artifact symlinks are not allowed')
        if not root.exists():
            raise Blocked(f'required artifact is missing: {name}')
        total = hashlib.sha256()
        for path in sorted(root.rglob('*')) if root.is_dir() else [root]:
            if path.is_symlink():
                raise Blocked('artifact symlinks are not allowed')
            if path.is_file():
                relative = str(path.relative_to(checkout))
                if is_secret(relative):
                    raise Blocked('artifact contains a protected filename; remove it from build inputs')
                total.update(relative.encode() + b'\0')
                with path.open('rb') as handle:
                    total.update(hashlib.file_digest(handle, 'sha256').digest())
        digests[name] = total.hexdigest()
    return digests


def http_check(row: dict, sha: str) -> dict:
    url, status = row['url'], row.get('status', 200)
    if not url.startswith(('https://', 'http://localhost:', 'http://127.0.0.1:')):
        raise Blocked('live checks need HTTPS')
    try:
        # Cloudflare answers the default Python agent with 403.
        request = urllib.request.Request(url, headers={'User-Agent': 'ship-helper/1 (+release smoke check)'})
        try:
            response = urllib.request.urlopen(request, timeout=20)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            body = response.read(1024 * 1024).decode('utf-8', errors='replace')
            if response.status != status:
                raise Blocked(f'{url} answered {response.status}, expected {status}')
    except (OSError, ValueError):
        raise Blocked(f'{url} could not be read')
    if row.get('contains', '').replace('{sha}', sha) not in body:
        raise Blocked(f'{url} does not show the expected text')
    return {'url': url, 'status': status, 'passed': True}


def settle(check, wait: float):
    """Repeat a read-only check while a fresh release spreads."""
    deadline = time.monotonic() + (SETTLE_SECONDS if wait is True else wait)
    delay = 3
    while True:
        try:
            return check()
        except Blocked:
            if time.monotonic() + delay >= deadline:
                raise
        time.sleep(delay)
        delay = min(30, delay * 2)


def is_store(row: dict) -> bool:
    """A row that puts an app in front of the public through a store waits for "submit it"."""
    return bool(re.search(r'production|submit|review', ' '.join([row.get('name', ''), *row['argv']]), re.I)) \
        and 'ship_mac.py' not in ' '.join(row['argv'])


def minutes(seconds: float) -> str:
    return f'{seconds:.0f} s' if seconds < 90 else f'{seconds / 60:.0f} min'


def confirmed(checkout: Path, row: dict, journal: Journal, name: str) -> dict:
    """What the provider says about this step, or Blocked when it does not show this commit."""
    label, flag = row.get('name', name), 'deployed' if name == 'deploy' else 'published'
    try:
        evidence = read_json(substitute(row['verify'], journal), contained(checkout, row.get('cwd', '.')),
                             min(300, row.get('timeout', 1800)))
    except Blocked as exc:
        raise Blocked(f'{label} is not confirmed: {exc}')
    if not isinstance(evidence, dict) or evidence.get('sha') != journal.data['sha'] or evidence.get(flag) is not True:
        raise Blocked(f'{label} is not confirmed for this commit')
    return evidence


def run_step(checkout: Path, row: dict, journal: Journal, name: str, say):
    """Start a step only if it never started. One that failed but still went out counts as done."""
    if journal.data.get('operations', {}).get(name):
        return
    label, started = row.get('name', name), time.monotonic()
    usual = journal.data.get('usual', {}).get(label)
    say(f'  {label}: started' + (f', usually {minutes(usual)}' if usual else ''))
    journal.intent(name)
    log = log_path(checkout, journal, name)
    result = execute(substitute(row['argv'], journal), contained(checkout, row.get('cwd', '.')), row.get('timeout', 1800), log)
    if result != 'passed':
        try:
            confirmed(checkout, row, journal, name)
        except Blocked:
            site = journal.data.get('site') or {}
            if name == 'deploy' and site.get('before') and live(site) == site['before']:
                journal.forget(name)
                raise Blocked(f'{label} {result}. The site did not change, so --resume runs it again. Log: {log}')
            raise Blocked(f'{label} {result}. It may or may not have gone out, so it was not repeated. Log: {log}')
    journal.done(name, seconds=round(time.monotonic() - started))


def prove_step(checkout: Path, row: dict, journal: Journal, name: str, say, *, readonly=False):
    """Wait until the provider shows this exact commit, then record what it shows."""
    label, started = row.get('name', name), time.monotonic()
    state = journal.data.get('operations', {}).get(name, {})
    fresh = not readonly and state.get('status') == 'done' and not state.get('verified')
    evidence = settle(lambda: confirmed(checkout, row, journal, name), fresh)
    ids = {k: evidence[k] for k in IDENTITY if type(evidence.get(k)) in (str, int)}
    if state.get('verified') and any(ids.get(k) != state[k] for k in IDENTITY if k in state):
        raise Blocked(f'{label} now shows a different build than this release published')
    if isinstance(evidence.get('status'), str):
        ids['release_status'] = evidence['status']
    seconds = state.get('seconds', 0) + (round(time.monotonic() - started) if fresh else 0)
    if not readonly:
        journal.done(name, sha=evidence['sha'], verified=True, seconds=seconds, **ids)
    detail = ' '.join(f'{k} {str(v)[:12]}' for k, v in ids.items() if k in ('version', 'build', 'release_status'))
    say(f'  {label}: confirmed {detail}'.rstrip() + (f' ({minutes(seconds)})' if fresh else ''))


def pages(rows: list[dict], sha: str, wait: float) -> list[str]:
    """Problems on the live pages, checked side by side."""
    def look(row):
        try:
            settle(lambda: http_check(row, sha), wait)
        except Blocked as exc:
            return str(exc)
    with ThreadPoolExecutor(8) as pool:
        return [p for p in pool.map(look, rows) if p]


def undo_site(journal: Journal, say) -> str:
    """Put the last good site version back and record it."""
    site = journal.data.get('site') or {}
    version = undo(site)
    say(f"  UNDONE: {site['name']} is back on version {version[:8]}")
    journal.save(phase='undone', blocker='the site was put back to its last good version')
    return version


def check_pages(profile: dict, journal: Journal, say, readonly: bool):
    """Prove the live pages still work. If this release broke one, put the last good site back."""
    if not readonly:
        mark_live(journal)
    smoke = profile.get('smoke', [])
    broken = pages(smoke, journal.data['sha'], 0 if readonly else PAGE_SECONDS)
    fresh = [p for p in broken if p not in journal.data.get('broken_before', [])]
    if fresh and not readonly:
        try:
            undo_site(journal, say)
        except Blocked as exc:
            raise Blocked(f"THE LIVE SITE IS BROKEN: {'; '.join(fresh)}. Undo failed: {exc}")
        raise Blocked(f"{'; '.join(fresh)}. The last good version is live again; fix this, land it and release")
    if broken:
        raise Blocked('; '.join(broken) + ('' if readonly else '. It was already failing before this release'))
    if smoke:
        say(f'  {len(smoke)} live page check(s) passed')


def finish(checkout: Path, profile: dict, journal: Journal, say=print, *, readonly=False, submit=False):
    deploys = profile['deploy']['mode'] == 'command'
    if not readonly and not journal.data.get('operations'):
        journal.save(broken_before=pages([r for r in profile.get('smoke', []) if '{sha}' not in r.get('contains', '')], journal.data['sha'], 0))
    if deploys and not (submit and journal.data['operations'].get('deploy', {}).get('verified')):
        if not readonly:
            run_step(checkout, profile['deploy'], journal, 'deploy', say)
        prove_step(checkout, profile['deploy'], journal, 'deploy', say, readonly=readonly)
        check_pages(profile, journal, say, readonly)
    problems, waiting = [], []
    with ThreadPoolExecutor(4) as pool:
        # Build one at a time, but do not sit idle while a store processes the previous one.
        proofs = []
        for number, row in enumerate(profile.get('publish', [])):
            name = f'publish-{number}'
            state = journal.data.get('operations', {}).get(name, {})
            if is_store(row) and not submit and not state:
                waiting.append(row.get('name', row['argv'][0]))
                continue
            if submit and state.get('verified'):
                continue
            try:
                if not readonly:
                    run_step(checkout, row, journal, name, say)
            except Blocked as exc:
                say(f'  {exc}')
                problems.append(str(exc))
                continue
            proofs.append(pool.submit(prove_step, checkout, row, journal, name, say, readonly=readonly))
        for proof in proofs:
            try:
                proof.result()
            except Blocked as exc:
                problems.append(str(exc))
    if not readonly:
        journal.save(waiting=waiting)
    if not deploys and not submit and any(v.get('verified') for v in journal.data.get('operations', {}).values()):
        check_pages(profile, journal, say, readonly)
    if problems:
        raise Blocked('; '.join(problems))


def mark_live(journal: Journal):
    if (site := journal.data.get('site')) and site.get('after') in (None, '', site.get('before')):
        journal.save(site={**site, 'after': live(site)})


def summary(profile: dict, journal: Journal) -> list[str]:
    """What people can use now, in the words the final report needs."""
    named = {'deploy': profile['deploy'], **{f'publish-{n}': r for n, r in enumerate(profile['publish'])}}
    lines = []
    for name, state in journal.data.get('operations', {}).items():
        row = named.get(name, {})
        label = row.get('name', name)
        kind = 'TEST BUILD' if re.search(r'testflight|internal', label + ' '.join(row.get('argv', [])), re.I) else 'LIVE'
        build = f" {state.get('version', '')} ({state['build']})" if state.get('build') else ''
        lines.append(f'  {kind:<10} {label}{build}')
    return lines + [f'  WAITING    {w}: say "submit it"' for w in journal.data.get('waiting', [])]


def reusable(repo: Path, sha: str, argv: list[str]) -> bool:
    """`ci ship` already ran these checks on this exact tree and kept a receipt."""
    if argv == ['just', 'check']:
        # `ci check` runs the stages in ci.toml, or `just check` when it lists none.
        config = subprocess.run(['git', '-C', str(repo), 'show', f'{sha}:ci.toml'], capture_output=True, text=True)
        if '[[stages]]' in config.stdout and not re.search(r'''^cmd\s*=\s*["']just check["']''', config.stdout, re.M):
            return False
    elif argv != ['ci', 'check']:
        return False
    try:
        return subprocess.run(['ci', 'status', sha], cwd=repo, capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def clean(checkout: Path, sha: str) -> bool:
    return git(checkout, 'rev-parse', 'HEAD') == sha and not git(checkout, 'status', '--porcelain', '--untracked-files=no')


def validate(repo: Path, profile: dict, journal: Journal, say) -> Path:
    """Run the profile's checks in a clean checkout of the landed commit."""
    sha = journal.data['sha']
    checkout = state_dir(repo) / f"validate-{journal.data['run_id']}-{sha[:12]}"
    git(repo, 'worktree', 'add', '--detach', str(checkout), sha)
    journal.save(validation_checkout=str(checkout))
    # Later steps use what the checks build, so only a check that builds nothing can be skipped.
    skip = not profile['artifacts'] and not profile['prepare']
    for phase in ('prepare', 'checks'):
        results = []
        for row in profile[phase]:
            command, started = shlex.join(row['argv']), time.monotonic()
            if phase == 'checks' and skip and row['cwd'] == '.' and reusable(repo, sha, row['argv']):
                result, note = 'passed', 'already passed when it landed'
            else:
                result = execute(row['argv'], contained(checkout, row['cwd']), row['timeout'], log_path(repo, journal, phase))
                note = f'{time.monotonic() - started:.0f} s'
            results.append({'command': command, 'status': result, 'note': note})
            journal.save(**{phase: results})
            if result != 'passed':
                raise Blocked(f'{command} {result}. Nothing was released. Log: {log_path(repo, journal, phase)}')
            say(f'  {command}: passed ({note})')
    if not clean(checkout, sha):
        raise Blocked('the checks changed committed files; fix the generator and land again')
    for name in profile['artifacts']:
        if not shutil.which('gitleaks'):
            raise Blocked('gitleaks is required to scan release artifacts')
        config = next((['--config', str(p)] for p in (checkout / '.gitleaks.toml', Path.home() / '.config/gitleaks/config.toml')
                       if p.is_file()), [])
        scan = execute(['gitleaks', 'dir', *config, str(checkout / name), '--redact', '--no-banner'], checkout, 300,
                       log_path(repo, journal, 'scan'))
        if scan != 'passed':
            raise Blocked(f'the secret scan of {name} {scan}. Log: {log_path(repo, journal, "scan")}')
    journal.save(artifacts=artifact_digests(checkout, profile['artifacts']), validated_sha=sha)
    return checkout


def destination(repo: Path, profile: dict) -> tuple[str, str]:
    remotes = git(repo, 'remote').splitlines()
    remote = profile.get('remote') or ('origin' if 'origin' in remotes else remotes[0] if len(remotes) == 1 else '')
    if not remote:
        raise Blocked('no clear remote; set `remote` in ship.toml')
    head = subprocess.run(['git', '-C', str(repo), 'symbolic-ref', '--short', f'refs/remotes/{remote}/HEAD'],
                          capture_output=True, text=True).stdout.strip()
    return remote, profile.get('main') or head.removeprefix(remote + '/') or 'main'


def remote_tip(repo: Path, remote: str, main: str) -> str:
    try:
        result = subprocess.run(['git', '-C', str(repo), 'ls-remote', '--exit-code', remote, f'refs/heads/{main}'],
                                capture_output=True, text=True, timeout=60, env=ENV)
    except (OSError, subprocess.TimeoutExpired):
        raise Blocked(f'cannot read {remote}/{main}')
    fields = result.stdout.split()
    if result.returncode or len(fields) != 2:
        raise Blocked(f'cannot read {remote}/{main}')
    return fields[0]


def prune(repo: Path, keep: str) -> list[str]:
    """Drop checkouts of earlier releases. Any edit in one is saved as a patch first."""
    root, gone = state_dir(repo), []
    for line in git(repo, 'worktree', 'list', '--porcelain').splitlines():
        path = Path(line.removeprefix('worktree '))
        if not line.startswith('worktree ') or path.parent.resolve() != root or not path.name.startswith('validate-') \
                or keep in path.name or not path.is_dir():
            continue
        patch = subprocess.run(['git', '-C', str(path), 'diff', '--binary', 'HEAD'], capture_output=True)
        if patch.returncode:
            continue
        if patch.stdout:
            (root / 'runs').mkdir(mode=0o700, exist_ok=True)
            (root / 'runs' / (path.name + '.patch')).write_bytes(patch.stdout)
        if subprocess.run(['git', '-C', str(repo), 'worktree', 'remove', '--force', str(path)], capture_output=True).returncode == 0:
            gone.append(path.name)
    return gone


def carry_back(repo: Path, run_id: str) -> list[str]:
    """Tracked files that packaging changed, such as build counters and appcasts."""
    checkout = state_dir(repo) / ('validate-mac-' + run_id)
    return git(checkout, 'diff', '--name-only', 'HEAD').splitlines() if checkout.is_dir() else []


def drop_unconfirmed(repo: Path, profile: dict, journal: Journal):
    """The provider shows these steps never went out, so let them run again in this same release."""
    checkout = Path(journal.data['validation_checkout'])
    for name, state in list(journal.data.get('operations', {}).items()):
        if not state.get('verified'):
            journal.forget(name)
    mac = state_dir(repo) / ('validate-mac-' + journal.data['run_id'])
    if mac.is_dir() and not any('ship_mac.py' in ' '.join(r['argv']) and f'publish-{n}' in journal.data['operations']
                                for n, r in enumerate(profile['publish'])):
        subprocess.run(['git', '-C', str(repo), 'worktree', 'remove', '--force', str(mac)], capture_output=True)
    if checkout.is_dir():
        git(checkout, 'reset', '--quiet', '--hard', journal.data['sha'])


def start(repo: Path, journal: Journal, profile: dict, sha: str, supersede: bool) -> Path | None:
    """The checkout of the release to continue, or None for a new one. A newer commit replaces a stopped release."""
    old = journal.data
    same = old.get('landed') == sha or old.get('validated_sha') == sha
    if not same or not (old.get('operations') or old.get('phase') == 'complete'):
        return None
    if old.get('phase') == 'undone' and not supersede:
        raise Blocked('this commit broke the live site and was undone; land a fix first')
    if old['profile_digest'] != profile['digest']:
        raise Blocked('the release profile changed since this commit was released; land a new commit')
    if supersede and old.get('phase') == 'undone':
        return None
    checkout = Path(old['validation_checkout'])
    if not checkout.is_dir() and not profile['artifacts']:
        git(repo, 'worktree', 'prune')
        git(repo, 'worktree', 'add', '--detach', str(checkout), sha)
    if supersede:
        drop_unconfirmed(repo, profile, journal)
    if not checkout.is_dir() or not clean(checkout, sha) or artifact_digests(checkout, profile['artifacts']) != old['artifacts']:
        raise Blocked('the checked files of this release changed; land a new commit')
    return checkout


@contextmanager
def slot(say):
    """Wait for one of two build slots, so shipping everything does not overload the Mac."""
    SLOTS.mkdir(parents=True, exist_ok=True)
    handles, told = [(SLOTS / f'slot-{n}').open('w') for n in (1, 2)], False
    try:
        while True:
            for handle in handles:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    yield
                    return
                except BlockingIOError:
                    continue
            if not told:
                say('  waiting for another project to finish releasing')
                told = True
            time.sleep(2)
    finally:
        for handle in handles:
            handle.close()


def release(repo: Path, sha='', resume=False, supersede=False, say=print, submit=False) -> int:
    """Release the landed commit. 0 when done, 2 when targets outside the profile remain."""
    with locked(repo), slot(say):
        return release_locked(repo, sha, resume, supersede, say, submit)


def release_locked(repo: Path, sha: str, resume: bool, supersede: bool, say, submit: bool) -> int:
    journal = Journal(repo)
    old = journal.read()
    if resume:
        if not old.get('landed'):
            raise Blocked('no release to resume')
        sha = old['landed']
        submit = old.get('submitting', False)
    elif submit and not sha and old.get('phase') == 'complete':
        sha = old['landed']  # send the build that was tested, not whatever landed since
    remote, main = destination(repo, load_profile(repo, sha) if sha else {})
    tip = remote_tip(repo, remote, main)
    sha = sha or tip
    subprocess.run(['git', '-C', str(repo), 'fetch', '--quiet', remote, main], capture_output=True, timeout=120, env=ENV)
    # Main may move on while a release runs. The commit being finished is still landed.
    if sha != tip and not (sha == old.get('landed') and (resume or submit) and subprocess.run(
            ['git', '-C', str(repo), 'merge-base', '--is-ancestor', sha, tip], capture_output=True).returncode == 0):
        raise Blocked(f'{remote}/{main} is at {tip[:12]}, not {sha[:12]}; land the work with `ci ship` first')
    profile = load_profile(repo, sha)
    if not profile:
        raise Blocked('no ship.toml at that commit; see references/profile.md')
    if not profile['checks']:
        raise Blocked('ship.toml needs the project checks')
    if profile['deploy']['mode'] == 'none' and not profile['publish']:
        raise Blocked('ship.toml has nothing to deploy or publish; landing it was the release')
    if submit and not any(is_store(r) for r in profile['publish']):
        raise Blocked('ship.toml has no store step; send the tested build with references/native.md')
    checkout, began = start(repo, journal, profile, sha, supersede), time.monotonic()
    say(f'{repo.name} {sha[:8]}' + (': sending to the stores' if submit else ''))
    left = submit and any(is_store(r) and not journal.data.get('operations', {}).get(f'publish-{n}', {}).get('verified')
                          for n, r in enumerate(profile['publish']))
    try:
        if checkout and old.get('phase') == 'complete' and not left:
            finish(checkout, profile, journal, say, readonly=True)
            say('ALREADY OUT, and every step still checks out')
        else:
            if not checkout:
                usual = {**old.get('usual', {}), **old.get('took', {})}
                good = old.get('landed') if old.get('phase') == 'complete' else old.get('previous')
                journal.data = {}
                journal.save(run_id='ship-' + uuid.uuid4().hex[:16], landed=sha, sha=sha, phase='validating', usual=usual,
                             previous=good, profile_digest=profile['digest'], main=main, remote=remote, operations={},
                             started_at=time.time())
                checkout = validate(repo, profile, journal, say)
                site = site_of(checkout, profile)
                journal.save(site={**site, 'before': live(site)} if site else {})
            journal.save(phase='releasing', blocker='', submitting=submit)
            finish(checkout, profile, journal, say, submit=submit)
            named = {'deploy': profile['deploy'], **{f'publish-{n}': r for n, r in enumerate(profile['publish'])}}
            took = {named[k].get('name', k): v['seconds'] for k, v in journal.data['operations'].items() if v.get('seconds')}
            journal.save(phase='complete', completed_at=time.time(), took=took, external_targets=profile.get('external_targets', []))
            say(f'DONE {repo.name} {sha[:8]} in {minutes(time.monotonic() - began)}')
            prune(repo, journal.data['run_id'])
        for line in summary(profile, journal):
            say(line)
    except Blocked as exc:
        if journal.data.get('phase') not in ('complete', 'undone'):
            journal.save(blocker=str(exc))
        raise
    if files := carry_back(repo, journal.data['run_id']):
        say('  packaging changed tracked files; land them next as bookkeeping: ' + ', '.join(files))
        say(f"    from {state_dir(repo) / ('validate-mac-' + journal.data['run_id'])}")
    if pending := profile.get('external_targets', []):
        say('STILL TO DO, outside ship.toml: ' + ', '.join(pending))
        return 2
    return 0
