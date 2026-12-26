"""One local CI build per Worker tree. Never promote CI's worktree or its dependencies."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import uuid

from ship_release import artifact_digests, clean, log_path, scan_artifacts
from ship_state import Blocked, Journal, contained, git, load_profile, write_private

OUTPUT = '.cloudflare/output'


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def environment():
    # No provider credentials, Vite overrides, Git hook state or inherited npm flags.
    env = {k: os.environ[k] for k in ('HOME', 'PATH', 'PROJECTS_DIR', 'CI_CACHE_DIR', 'CI_STATE_DIR') if k in os.environ}
    return dict(env, CI='1', CI_SCOPE='full', CI_FRESH_INSTALL='1', GIT_TERMINAL_PROMPT='0',
                npm_config_fund='false', npm_config_audit='false')


def inputs(root, profile):
    env = environment()
    tools = ['node', 'pnpm' if (root / 'pnpm-lock.yaml').exists() else 'npm', 'git', 'gitleaks', 'cf', 'ci']
    paths = []
    for tool in tools:
        if not (path := shutil.which(tool)):
            raise Blocked(f'{tool} is required to prepare a Worker')
        paths.append(Path(path).resolve(strict=True))
    home = Path.home()
    paths.extend([Path(__file__), Path(__file__).with_name('ship_release.py'), Path(__file__).with_name('ship_state.py'),
                  home / '.npmrc', home / '.config/gitleaks/config.toml', home / '.agents/checks/fleet-agent-guard.py'])
    paths += [p.parent.parent / 'package.json' for p in paths if p.parent.name == 'bin']
    files = {str(p.resolve()): digest(p) for p in paths if p.is_file()}
    return hashlib.sha256(json.dumps([env, files, profile['digest']], sort_keys=True).encode()).hexdigest()


def generated(root, profile, refresh=False):
    if source := profile.get('generated'):
        if refresh:
            subprocess.run(source['argv'], cwd=root, env=environment(), check=True, timeout=60,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        return digest(contained(root, source['path']))
    return None


def checks_for(profile):
    return [{'command': k, 'status': 'passed', 'note': 'CI'} for k in profile['ci_build']]


def check_cli(root):
    # The clean deployment checkout has no node_modules. Match its CLI to the locked install.
    locked = json.loads((root / 'node_modules/cf/package.json').read_text())['version']
    installed = subprocess.check_output(['cf', '--version'], cwd=root, env=environment(), text=True, timeout=15)
    if installed.strip() != locked:
        raise Blocked(f'the global cf CLI must match the locked version {locked}')


def gates(report, profile, sha, tree):
    stages = report['stages']
    passed = {s['name'] for s in stages if s['status'] == 'pass' and s['exit_code'] == 0}
    missing = set(profile['ci_build']) - passed
    if (report['commit_sha'] != sha or report['tree_sha'] != tree or report['passed'] is not True
            or missing or any(s['status'] == 'fail' for s in stages)):
        raise Blocked(f'CI did not prove the release tree and all gates. Missing {sorted(missing)}')
    return checks_for(profile)


def prepare(repo, sha):
    """Run CI in a disposable checkout. Only an atomic, completed record is consumable."""
    if not re.fullmatch('[a-f0-9]{40}', sha):
        raise Blocked('preparation needs a full commit SHA')
    profile = load_profile(repo, sha)
    if not profile.get('ci_build'):
        raise Blocked('no CI build configured')
    tree = git(repo, 'rev-parse', sha + '^{tree}')
    journal = Journal(repo)
    cache = journal.path.parent / 'prepared'
    if cache.is_symlink() or cache.parent.is_symlink():
        raise Blocked('unsafe CI cache path')
    cache.parent.mkdir(mode=0o700, exist_ok=True)
    cache.mkdir(mode=0o700, exist_ok=True)
    journal.data = {'run_id': 'ci-' + uuid.uuid4().hex[:16]}
    log = log_path(journal, 'build')
    log.parent.mkdir(mode=0o700, exist_ok=True)
    # One writer per repo. A failed or interrupted recheck must retire the old pass.
    # Use a separate lock because --land already holds the release lock when it runs CI.
    with (cache / 'writer.lock').open('a') as lock, tempfile.TemporaryDirectory(dir=cache) as temp:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ready = cache / 'ready'
        if ready.exists() or ready.is_symlink():
            ready.rename(Path(temp) / 'old')
        root = Path(temp) / 'source'
        git(repo, 'worktree', 'add', '--detach', str(root), sha)
        try:
            before = inputs(root, profile)
            ci = os.environ.get('SHIP_CI') or shutil.which('ci')
            if not ci or Path(ci).resolve() != Path(shutil.which('ci') or '').resolve():
                raise Blocked('put the checking ci binary first on PATH')
            env = dict(environment(), CI_BASE=os.environ.get('CI_BASE', ''))
            with log.open('xb') as out:
                os.fchmod(out.fileno(), 0o600)
                run = subprocess.run([ci, 'check', '--force', '--no-cache', '--in-place', '--json'],
                                     cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=out, timeout=1200)
                out.write(run.stdout)
            if run.returncode:
                raise Blocked(f'CI failed. See {log}')
            report = json.loads(run.stdout)
            checks = gates(report, profile, sha, tree)
            if not clean(root, sha) or before != inputs(root, profile):
                raise Blocked('build inputs changed during CI')
            check_cli(root)
            if not (root / OUTPUT / 'v1/config.json').is_file():
                raise Blocked('CI did not produce a Worker build')
            artifacts = artifact_digests(root, [OUTPUT])
            scan_artifacts(root, profile, journal)
            receipt = dict(ci_tree=tree, inputs=before, generated=generated(root, profile), checks=checks,
                           artifacts=artifacts, built_at=time.time(), source=sha)
            bundle = Path(temp) / 'bundle'
            bundle.mkdir()
            (root / OUTPUT).rename(bundle / 'output')
            write_private(bundle / 'receipt.json', receipt)
            bundle.rename(ready)
            return report
        finally:
            git(repo, 'worktree', 'remove', '--force', str(root))


def verify(root, record):
    if not clean(root, record['sha']) or artifact_digests(root, [OUTPUT]) != record['artifacts']:
        raise Blocked('release checkout or Worker output changed before deployment')


def promote(repo, profile, journal, say):
    sha = journal.data['sha']
    tree = git(repo, 'rev-parse', sha + '^{tree}')
    root = journal.path.parent / f"validate-{journal.data['run_id']}-{sha[:12]}"
    git(repo, 'worktree', 'add', '--detach', str(root), sha)
    ready = journal.path.parent / 'prepared' / 'ready'
    target = contained(root, OUTPUT)
    if target != root / OUTPUT or target.exists() or target.is_symlink():
        raise Blocked('Worker output must be generated in a fresh directory')
    for attempt in range(2):
        try:
            if any(p.is_symlink() for p in (ready.parent, ready, ready / 'receipt.json', ready / 'output')):
                raise Blocked('unsafe CI output path')
            record = json.loads((ready / 'receipt.json').read_text())
            if (record['ci_tree'] != tree or not 0 <= time.time() - record['built_at'] <= 3600
                    or not re.fullmatch('[a-f0-9]{40}', record['source'])
                    or (record['source'] != sha and git(repo, 'rev-parse', record['source'] + '^{tree}') != tree)
                    or record['inputs'] != inputs(root, profile)
                    or record['checks'] != checks_for(profile)
                    or record['generated'] != generated(root, profile, refresh=True)):
                raise Blocked('stale CI build')
            shutil.copytree(ready / 'output', target, symlinks=True)
            verify(root, dict(record, sha=sha))
            if json.loads((ready / 'receipt.json').read_text()) != record:
                raise Blocked('CI restarted during verification')
            break
        except (Blocked, ValueError, TypeError, OSError, KeyError) as exc:
            if attempt:
                raise Blocked('could not verify the rebuilt output') from exc
            say('  CI output missing or changed. Rebuilding once.')
            if target.exists():
                if target.is_symlink() or target.resolve() != target:
                    raise Blocked('unsafe destination for Worker output')
                shutil.rmtree(target)
            prepare(repo, sha)
    journal.save(validation_checkout=str(root), validated_sha=sha, ci_tree=tree, artifacts=record['artifacts'],
                 checks=record['checks'], built_from=record['source'])
    say(f"  verified {len(record['checks'])} CI checks and Worker output from {record['source'][:8]}")
    return root
