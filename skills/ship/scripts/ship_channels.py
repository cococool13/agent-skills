"""Specialized public channels that also ship updater archives."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from ship_mac import fetch, run, verify_bytes

SPIRAL = 'https://github.com/cococool13/spiral/releases/latest/download/'


def spiral_package():
    app = Path('apps/spiral')
    version = json.loads((app / 'src-tauri/tauri.conf.json').read_text())['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise SystemExit('Expected a stable Spiral version')
    with fetch(SPIRAL + 'latest.json') as response:
        latest = json.load(response)['version'].removeprefix('v')
    if tuple(map(int, version.split('.'))) <= tuple(map(int, latest.split('.'))):
        raise SystemExit('Bump the Spiral release version before landing')
    run('pnpm', 'install', '--frozen-lockfile', cwd=app)
    run('pnpm', 'build-sidecar', cwd=app)
    run('pnpm', 'tauri', 'build', '--target', 'universal-apple-darwin', '--bundles', 'app,dmg', cwd=app)
    bundle = app / 'src-tauri/target/universal-apple-darwin/release/bundle'
    dmg = bundle / 'dmg' / f'Spiral_{version}_universal.dmg'
    run('xcrun', 'stapler', 'validate', bundle / 'macos/Spiral.app')
    run('spctl', '--assess', '--type', 'execute', bundle / 'macos/Spiral.app')
    run('bash', 'scripts/guardrails/check-dmg-release.sh', dmg, '--skip-live')
    output = Path('dist')
    output.mkdir()
    for file in [dmg, bundle / 'macos/Spiral.app.tar.gz', bundle / 'macos/Spiral.app.tar.gz.sig']:
        shutil.copyfile(file, output / file.name)
    run('node', app / 'scripts/make-release-manifest.mjs', '--no-windows', '--dir', output,
        '--version', version, '--repo', 'cococool13/spiral')


def spiral_publish(sha):
    version = json.loads(Path('dist/latest.json').read_text())['version'].removeprefix('v')
    run('gh', 'release', 'create', 'v' + version, '--repo', 'cococool13/spiral', '--target', sha,
        '--generate-notes', *sorted(Path('dist').glob('[A-Za-z]*')))


def spiral_verify():
    for name in ('latest.json', 'SHA256SUMS.txt', 'Spiral.app.tar.gz', 'Spiral.app.tar.gz.sig'):
        verify_bytes(SPIRAL + name, Path('dist', name))
