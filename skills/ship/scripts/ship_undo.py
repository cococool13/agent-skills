"""Put a Cloudflare site back to the version that was live before a release."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess

from ship_state import Blocked, git

CONFIGS = ('*wrangler*.json*', '*wrangler.toml', '*cloudflare.config.ts')


def cf(*args: str):
    try:
        result = subprocess.run(['cf', *args, '--quiet'], capture_output=True, text=True, timeout=60,
                                stdin=subprocess.DEVNULL, cwd=Path.home())
        return json.loads(result.stdout) if result.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def site_of(checkout: Path, profile: dict) -> dict:
    """The one Worker or Pages project this repository publishes, or {} when that is not clear."""
    argv = ' '.join(a for row in (profile['deploy'], *profile['publish']) for a in row.get('argv', []))
    if named := re.search(r'--project-name[= ]([\w-]+)', argv):
        return {'kind': 'pages', 'name': named[1]}
    found = set()
    for name in git(checkout, 'ls-files', '--', *CONFIGS).splitlines():
        if re.search(r'(^|/)(_archive|node_modules|tests?)/|preview|staging', name) or not (checkout / name).is_file():
            continue
        text = (checkout / name).read_text(errors='replace')
        if match := re.search(r'''(?m)^\s*"?name"?\s*[:=]\s*["']([\w-]+)["']''', text):
            found.add(('pages' if 'pages_build_output_dir' in text else 'worker', match[1]))
    return dict(zip(('kind', 'name'), found.pop())) if len(found) == 1 else {}


def live(site: dict) -> str:
    """The version serving all traffic now, or '' when it cannot be told."""
    if not site:
        return ''
    try:
        if site['kind'] == 'pages':
            return cf('pages', 'get', site['name'])['canonical_deployment']['id']
        versions = cf('workers', 'deployments', 'list', '--worker', site['name'])['deployments'][0]['versions']
        return versions[0]['version_id'] if len(versions) == 1 else ''
    except (KeyError, IndexError, TypeError):
        return ''


def undo(site: dict) -> str:
    """Restore site['before']. Refuses when someone has deployed since this release."""
    before, after = site.get('before'), site.get('after')
    if not before or not after or before == after:
        raise Blocked('this release has no earlier site version to go back to; see references/cloudflare.md')
    now = live(site)
    if now == before:
        return before
    if now != after:
        raise Blocked(f"{site['name']} has been deployed again since this release, so it was left alone")
    if site['kind'] == 'pages':
        cf('pages', 'deployments', 'rollback', before, '--project-name', site['name'], '--force')
    else:
        cf('workers', 'deployments', 'create', '--worker', site['name'], '--strategy', 'percentage',
           '--versions', json.dumps([{'version_id': before, 'percentage': 100}]))
    if live(site) != before:
        raise Blocked(f"could not put {site['name']} back to {before[:8]}; do it with references/cloudflare.md now")
    return before
