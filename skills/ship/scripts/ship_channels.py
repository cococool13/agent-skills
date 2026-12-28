"""Specialized public channels that also ship updater archives."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from email.utils import formatdate
from pathlib import Path

from ship_mac import SPARKLE, digest, fetch, run, verify_bytes

CESURA = 'https://cesura.pages.dev'
MIRROR = 'https://pub-692825dd76244bd8b1fa47f49f68b350.r2.dev'
SPIRAL = 'https://github.com/cococool13/spiral/releases/latest/download/'


def cesura_package():
    project = Path('Apps/Mac/project.yml').read_text()
    version, = re.findall(r'MARKETING_VERSION: "([0-9.]+)"', project)
    build, = re.findall(r'CURRENT_PROJECT_VERSION: "(\d+)"', project)
    feed = Path('site/appcast.xml')
    with fetch(CESURA + '/appcast.xml') as response:
        live = ET.fromstring(response.read(4194304))
    previous = ET.parse(feed)
    if [i.attrib for i in live.iter('enclosure')] != [i.attrib for i in previous.iter('enclosure')]:
        raise SystemExit('Reconcile Cesura feed history before releasing')
    if int(build) <= int(live.findtext('./channel/item/' + SPARKLE + 'version') or '0'):
        raise SystemExit('Bump the Cesura build before landing')
    if f'Cesura-{version}.' in Path('site/downloads.sha256').read_text():
        raise SystemExit('Use a new Cesura version')
    if f'/download/Cesura-{version}.dmg' not in Path('site/public/index.html').read_text():
        raise SystemExit('Update the Cesura site version before landing')
    run('scripts/sync-releases-from-r2.sh')
    public = subprocess.check_output(['swift', 'scripts/sparkle-key.swift', 'keychain-pub'], text=True).strip()
    if not public:
        raise SystemExit('Missing Sparkle signing identity')
    run('scripts/package.sh', VERSION=version, BUILD=build, SPARKLE_PUBLIC_KEY=public,
        FEED_URL=CESURA + '/appcast.xml')
    archive = Path(f'dist/Cesura-{version}.zip')
    signature = subprocess.check_output(['swift', 'scripts/sparkle-key.swift', 'keychain-sign', archive],
                                        text=True).strip()
    ET.register_namespace('sparkle', SPARKLE[1:-1])
    item = ET.Element('item')
    for key, value in [('title', version), (SPARKLE + 'version', build),
                       (SPARKLE + 'shortVersionString', version), ('pubDate', formatdate(usegmt=True)),
                       (SPARKLE + 'minimumSystemVersion', '26.0')]:
        ET.SubElement(item, key).text = value
    ET.SubElement(item, 'enclosure', {'url': CESURA + '/download/' + archive.name,
                  'type': 'application/octet-stream', 'length': str(archive.stat().st_size),
                  SPARKLE + 'edSignature': signature})
    channel = previous.getroot().find('channel')
    if channel is None:
        raise SystemExit('Invalid Cesura feed')
    channel.insert(1, item)
    previous.write(feed, encoding='utf-8', xml_declaration=True)
    shutil.copyfile(feed, 'dist/appcast.xml')
    with Path('site/downloads.sha256').open('a') as pins, Path('site/public/_redirects').open('a') as redirects:
        for file in (archive, archive.with_suffix('.dmg')):
            print(digest(file), file.name, sep='  ', file=pins)
            print(f'/download/{file.name} {MIRROR}/download/{file.name} 302', file=redirects)
    run('scripts/stage-site.sh', version, APPCAST=str(feed), KEEP_DOWNLOADS='dist/keep-downloads',
        SIGN_UPDATE=f'build/package-{version}/SourcePackages/artifacts/sparkle/Sparkle/bin/sign_update')


def cesura_publish(dmg):
    # Wrangler guesses the type from the bytes and calls an LZMA disk image application/x-xz.
    for file, kind in ((dmg, 'application/x-apple-diskimage'), (dmg.with_suffix('.zip'), 'application/zip')):
        run('npx', 'wrangler', 'r2', 'object', 'put', 'cesura-releases/download/' + file.name,
            '--file', '../' + str(file), '--content-type', kind, '--remote', cwd='site')
        verify_bytes(MIRROR + '/download/' + file.name, file)
    run('npx', 'wrangler', 'pages', 'deploy', '../dist/site-deploy', '--project-name=cesura',
        '--branch=main', cwd='site')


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
