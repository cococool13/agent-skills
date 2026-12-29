"""Specialized public channels that also ship updater archives."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from ship_mac import fetch, run, verify_bytes

SPIRAL = 'https://github.com/cococool13/spiral/releases/latest/download/'


def spiral_package():
    """Builds dist/ and a draft release. The updater signature is made in GitHub Actions."""
    run('node', 'apps/spiral-blood/package.mjs')
    dmg, = Path('dist').glob('Spiral_*_universal.dmg')
    run('bash', 'scripts/guardrails/check-dmg-release.sh', dmg, '--skip-live')


def spiral_publish(sha):
    version = json.loads(Path('dist/spiral-3.json').read_text())['version']
    run('gh', 'release', 'edit', 'v' + version, '--repo', 'cococool13/spiral', '--target', sha,
        '--draft=false', '--latest')


def spiral_verify():
    for name in ('spiral-3.json', 'latest.json', 'SHA256SUMS.txt', 'Spiral.app.tar.gz', 'Spiral.app.tar.gz.sig'):
        verify_bytes(SPIRAL + name, Path('dist', name))
