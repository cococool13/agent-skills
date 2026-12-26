"""The release profile, the repository lock and the saved record of each release."""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import tomllib

SECRET_RE = re.compile(
    r"(password|secret|credential|bitwarden|1password|lastpass|keepass|"
    r"recovery.?code|backup.?code|seed.?phrase|mnemonic|id_rsa|id_ed25519|"
    r"service-account|keychain|(?:^|/)(?:auth|mcp_credentials)\.json$|\.netrc$|\.npmrc$|"
    r"\.p8$|\.pfx$|\.pem$|\.key$|\.p12$|(?:^|/)\.env(?:$|\.)|(?:^|/)\.envrc$|(?:^|/)\.dev\.vars$)",
    re.I,
)
# Committed templates. Real env files stay secret.
EXAMPLE_ENV_RE = re.compile(r"(?:^|/)\.env(?:\.[^/]+)*\.(?:example|sample|template)$", re.I)
SOURCE_SUFFIXES = {'.swift', '.py', '.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.go',
                   '.rs', '.java', '.kt', '.c', '.h', '.cpp', '.hpp', '.rb', '.sh', '.sql'}
PROTECTED_LOCATION = re.compile(r'(?:^|/)(?:\.env(?:$|\.)|\.dev\.vars|id_rsa|id_ed25519|\.ssh/|\.config/secrets/)', re.I)
FIELDS = {'version', 'main', 'remote', 'external_targets', 'checks', 'prepare', 'deploy', 'publish', 'mac', 'smoke',
          'artifacts', 'ci_build', 'generated', 'integration'}  # integration is ignored: `ci ship` lands everything


class Blocked(RuntimeError):
    pass


def is_secret(path: str) -> bool:
    """A file name that may hold a credential. Source code about credentials is still source."""
    if EXAMPLE_ENV_RE.search(path) or (Path(path).suffix.lower() in SOURCE_SUFFIXES and not PROTECTED_LOCATION.search(path)):
        return False
    return bool(SECRET_RE.search(path))


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True)
    if result.returncode:
        raise Blocked(f'git {args[0]} failed in {repo}')
    return result.stdout.rstrip()


def state_dir(repo: Path) -> Path:
    common = Path(git(repo, 'rev-parse', '--git-common-dir'))
    common = common if common.is_absolute() else repo / common
    return common.resolve() / 'ship'


def public_mark(state: Path, run_id: str) -> Path:
    return state / 'logs' / (run_id + '-public')


@contextmanager
def locked(repo: Path):
    directory = state_dir(repo)
    if directory.is_symlink():
        raise Blocked('ship state directory must not be a symlink')
    directory.mkdir(mode=0o700, exist_ok=True)
    os.chmod(directory, 0o700)
    fd = os.open(directory / 'release.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Blocked('another release is running for this repository; wait for it')
        yield directory
    finally:
        os.close(fd)


def contained(root: Path, value: str) -> Path:
    if not isinstance(value, str) or Path(value).is_absolute():
        raise Blocked('profile paths must be relative to the release checkout')
    target = (root / value).resolve()
    if not target.is_relative_to(root.resolve()):
        raise Blocked('profile path escapes the release checkout')
    return target


def command(row: object, releasing=False) -> dict:
    """One profile row. A row that releases something also needs a read-only verify command."""
    if not isinstance(row, dict) or set(row) - ({'argv', 'cwd', 'timeout'} | ({'verify', 'name'} if releasing else set())):
        raise Blocked('command accepts only argv, cwd, timeout' + (', name and verify' if releasing else ''))
    argv, timeout = row.get('argv'), row.get('timeout', 1800 if releasing else 900)
    if not isinstance(argv, list) or not argv or any(not isinstance(a, str) or '\0' in a for a in argv):
        raise Blocked('command argv must be a nonempty array of strings')
    if not releasing and any(a in ('--submit', 'review-send') for a in argv):
        raise Blocked('App Review submission belongs in a publish row')
    if any(SECRET_RE.search(a) and not EXAMPLE_ENV_RE.search(a) for a in argv):
        raise Blocked('release commands must not name protected files or credentials')
    if type(timeout) is not int or not 1 <= timeout <= 86400:
        raise Blocked('command timeout must be 1..86400 seconds')
    item = {'argv': argv, 'cwd': row.get('cwd', '.'), 'timeout': timeout}
    contained(Path('/release'), item['cwd'])
    if releasing:
        if 'verify' not in row:
            raise Blocked('every deploy and publish needs a read-only JSON verify command')
        item['verify'] = command({'argv': row['verify']})['argv']
        if 'name' in row:
            if not isinstance(row['name'], str) or not row['name'].strip():
                raise Blocked('name must be nonempty text')
            item['name'] = row['name']
    return item


def rows(profile: dict, key: str) -> list:
    value = profile.get(key, [])
    if not isinstance(value, list):
        raise Blocked(f'{key} must be an array')
    return value


def load_profile(repo: Path, sha: str = '') -> dict:
    """ship.toml as committed at `sha`, or in the working tree; else the private copy in Git's ship folder."""
    raw = None
    if sha:
        shown = subprocess.run(['git', '-C', str(repo), 'show', f'{sha}:ship.toml'], capture_output=True)
        raw = shown.stdout if shown.returncode == 0 else None
    elif (repo / 'ship.toml').is_file():
        raw = (repo / 'ship.toml').read_bytes()
    if raw is None:
        private = state_dir(repo) / 'profile.toml'
        if not private.is_file() or private.is_symlink():
            return {}
        raw = private.read_bytes()
    try:
        profile = tomllib.loads(raw.decode())
    except ValueError:
        raise Blocked('cannot parse ship.toml')
    if set(profile) - FIELDS:
        raise Blocked('unknown ship.toml field; see references/profile.md')
    if profile.get('version', 1) != 1:
        raise Blocked('unsupported profile version')
    for key in ('main', 'remote'):
        if key in profile and (not isinstance(profile[key], str) or not profile[key] or profile[key].startswith('-')):
            raise Blocked(f'invalid {key} in profile')
    if any(not isinstance(t, str) or not t.strip() for t in rows(profile, 'external_targets')):
        raise Blocked('external_targets must be a list of names')
    for key in ('checks', 'prepare'):
        profile[key] = [command(row) for row in rows(profile, key)]
    profile['publish'] = [command(row, releasing=True) for row in rows(profile, 'publish')]
    if 'mac' in profile:
        from ship_mac import CHANNELS
        product = profile['mac']
        if not isinstance(product, str) or product not in CHANNELS:
            raise Blocked('mac must name a channel in ship_mac.py')
        if any(a.endswith('/ship_mac.py') for row in profile['publish'] for a in row['argv']):
            raise Blocked('Mac channel is already configured; remove the duplicate publication')
        def mac_command(action):
            return ['python3', '{helper}/ship_mac.py', action, product, '{sha}', '{run_id}']
        profile['publish'].insert(0, {'name': product + ' Mac + site', 'argv': mac_command('publish'),
                                     'verify': mac_command('verify'), 'timeout': 5400, 'cwd': '.'})
        profile.setdefault('smoke', []).append({'url': f'https://{CHANNELS[product][0]}'})
    profile['artifacts'] = rows(profile, 'artifacts')
    for item in profile['artifacts']:
        contained(Path('/release'), item)
    deploy = profile.get('deploy', {'mode': 'none'})
    if not isinstance(deploy, dict) or deploy.get('mode') not in ('none', 'command'):
        raise Blocked('deploy.mode must be none or command')
    if deploy['mode'] == 'command':
        deploy = {'mode': 'command', **command({k: v for k, v in deploy.items() if k != 'mode'}, releasing=True)}
    for row in rows(profile, 'smoke'):
        if (not isinstance(row, dict) or set(row) - {'url', 'contains', 'status'} or not isinstance(row.get('url'), str)
                or not isinstance(row.get('contains', ''), str) or type(row.get('status', 200)) is not int
                or not 100 <= row.get('status', 200) <= 599):
            raise Blocked('smoke rows take url, contains (text) and status (100-599)')
    if 'ci_build' in profile:
        required = rows(profile, 'ci_build')
        if (not all(isinstance(k, str) and k for k in required) or 'build' not in required
                or len(set(required)) != len(required) or profile['prepare'] or profile['checks'] or profile['publish']
                or profile['artifacts'] != ['.cloudflare/output'] or deploy.get('cwd') != '.'
                or deploy.get('argv') != ['cf', 'deploy', '--prebuilt', '--message', '{sha}']):
            raise Blocked('ci_build requires named CI gates and a prebuilt-only Worker deployment')
        if 'generated' in profile:
            source = profile['generated']
            if not isinstance(source, dict) or set(source) != {'argv', 'path'}:
                raise Blocked('generated requires argv and path')
            command({'argv': source['argv']})
            contained(Path('/release'), source['path'])
    elif 'generated' in profile:
        raise Blocked('generated requires ci_build')
    profile.update(deploy=deploy, digest=hashlib.sha256(raw).hexdigest())
    return profile


def write_private(path: Path, data: dict):
    """Replace a file in one step, so a crash never leaves half a record."""
    if path.parent.is_symlink():
        raise Blocked('ship state must not be a symlink')
    path.parent.mkdir(mode=0o700, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.write-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as handle:
            json.dump(data, handle, separators=(',', ':'))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


class Journal:
    """What this release has started and confirmed. Saved before and after every step."""

    def __init__(self, repo: Path):
        self.path = state_dir(repo) / 'latest.json'
        self.data = {}
        self.writing = threading.RLock()  # steps are confirmed side by side

    def read(self) -> dict:
        if self.path.is_symlink():
            raise Blocked('journal must not be a symlink')
        if self.path.exists():
            self.data = json.loads(self.path.read_text())
        return self.data

    def save(self, **updates):
        with self.writing:
            self.data.update(updates)
            run_id = self.data.get('run_id')
            if run_id and (not isinstance(run_id, str) or not re.fullmatch(r'[A-Za-z0-9-]{1,80}', run_id)):
                raise Blocked('invalid release run identity')
            write_private(self.path, self.data)
            if run_id:
                write_private(self.path.parent / 'runs' / (run_id + '.json'), self.data)

    def intent(self, name: str):
        self.record(name, status='uncertain')

    def done(self, name: str, **evidence):
        self.record(name, status='done', **evidence)

    def record(self, name: str, **facts):
        with self.writing:
            self.data.setdefault('operations', {})[name] = facts
            self.save()

    def forget(self, name: str):
        with self.writing:
            self.data.get('operations', {}).pop(name, None)
            self.save()
