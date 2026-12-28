"""Package in a disposable release checkout. Verify the public bytes on every run."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

from ship_state import public_mark, state_dir

# Product: production origin, direct download, signed feed, existing publisher.
CHANNELS = {
    'Aftersay': ('aftersay.cohencool.workers.dev', 'download/Aftersay.dmg', 'appcast.xml', 'release'),
    'Balright': ('balright.cohencool.workers.dev', 'downloads/Balright.dmg', 'appcast.xml', 'cf'),
    'Berth': ('berth.cohencool.com', 'downloads/Berth.dmg', 'appcast.xml', 'cf'),
    'Cesura': ('cesura.pages.dev', 'download/{file}', 'appcast.xml', 'cesura'),
    'Spiral': ('github.com/cococool13/spiral', 'releases/latest/download/{file}', '', 'spiral'),
    'Ember': ('ember.cohencool.workers.dev', 'downloads/Ember.dmg', 'appcast.xml', 'deploy-site'),
    'Halo': ('cohencool.com/halo', 'download/Halo.dmg', 'appcast.xml', 'release'),
    'Skel': ('lumen.cohencool.com', 'downloads/Skel.dmg', '', 'deploy-site'),
    'Margin': ('margin.cohencool.com', 'download/Margin.dmg', '', 'release'),
    'Mothlight': ('mothlight.cohencool.workers.dev', 'Mothlight.dmg', 'appcast.xml', 'deploy-site'),
    'Pivot': ('pivot-5sx.pages.dev', 'download/Pivot.dmg', 'updates/appcast.xml', 'pivot'),
    'Quire': ('quire-ebz.pages.dev', 'download/{file}', 'appcast.xml', 'quire'),
    'Unboxed': ('unboxed.cohencool.workers.dev', 'download/Unboxed.dmg', '', 'release'),
}
# Products whose checkout in ~/src has another name.
CHECKOUTS = {'Skel': 'lumen', 'Spiral': 'spiral-collection'}
SPARKLE = '{http://www.andymatuschak.org/xml-namespaces/sparkle}'


def fetch(url):
    if not url.startswith('https://'):
        raise SystemExit('Expected HTTPS')
    req = urllib.request.Request(url, headers={'User-Agent': 'ship-helper/1', 'Cache-Control': 'no-cache'})
    return urllib.request.urlopen(req, timeout=45)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_bytes(url, path):
    with fetch(url) as response:
        if hashlib.file_digest(response, 'sha256').hexdigest() != digest(path):
            raise SystemExit('Public download differs from the signed artifact')


def enclosure(xml):
    item = ET.fromstring(xml).find('./channel/item')
    if item is None or (file := item.find('enclosure')) is None or not file.get(SPARKLE + 'edSignature'):
        raise SystemExit('Missing signed Sparkle enclosure')
    return file.attrib


def artifact(product):
    name = Path('dist', product + '.dmg')
    if not name.exists():
        name, = Path('dist').glob(product + ('_*.dmg' if product == 'Spiral' else '-*.dmg'))
    if name.is_symlink() or not name.is_file() or not name.stat().st_size:
        raise SystemExit('Missing release DMG')
    return name


def verify(product, sha):
    host, direct, feed, _ = CHANNELS[product]
    origin = 'https://' + host + '/'
    dmg = artifact(product)
    receipt = json.loads(Path('dist/.ship-dmg.json').read_text())
    if receipt != {'sha': sha, 'product': product, 'sha256': digest(dmg)}:
        raise SystemExit('Release evidence changed')
    url = origin + direct.format(file=dmg.name)
    verify_bytes(url, dmg)
    if product == 'Spiral':
        from ship_channels import spiral_verify
        spiral_verify()
    if product == 'Unboxed':
        verify_bytes(origin + 'download/unboxed', Path('dist/unboxed'))
    if feed:
        with fetch(origin + feed) as response:
            entry = enclosure(response.read(4 * 1024 * 1024))
        link = entry['url']
        if not link.startswith(origin):
            raise SystemExit('Unexpected update origin')
        archive = dmg
        if product in ('Pivot', 'Quire', 'Cesura'):
            archive = Path('build/updates' if product == 'Pivot' else 'dist', Path(urlsplit(link).path).name)
        if int(entry['length']) != archive.stat().st_size:
            raise SystemExit('Sparkle length mismatch')
        local = {'Balright': 'site', 'Mothlight': 'site', 'Pivot': 'build/updates'}.get(product, 'dist')
        signed = enclosure(Path(local, 'appcast.xml').read_bytes())
        if any(entry[k] != signed[k] for k in ('url', 'length', SPARKLE + 'edSignature')):
            raise SystemExit('Live appcast differs from the signed release')
        if link != url:
            verify_bytes(link, archive)
    return {'published': True, 'sha': sha, 'id': product, 'sha256': receipt['sha256']}


def run(*args, cwd='.', **env):
    subprocess.run(args, cwd=cwd, env={**os.environ, **env}, check=True)


def publish(product, sha, going_public):
    host, _, feed, publisher = CHANNELS[product]
    for subdir in ('worker', 'site', 'site/web'):
        if Path(subdir, 'package-lock.json').is_file():
            run('npm', 'ci', cwd=subdir)
    env = {}
    if product in ('Balright', 'Quire'):
        with fetch('https://' + host + '/' + feed) as response:
            previous_feed = response.read(4194304)
            latest = ET.fromstring(previous_feed).findtext('./channel/item/' + SPARKLE + 'version')
        if not latest or not latest.isdecimal():
            raise SystemExit('Cannot determine current Sparkle build')
        if product == 'Balright':
            counter = Path('scripts/build-number')
            counter.write_text(str(max(int(counter.read_text()), int(latest))) + '\n')
        else:
            env['BUILD'] = str(int(latest) + 1)
    if product == 'Quire':
        # A Pages upload replaces the entire tree. Preserve older enclosures.
        previous = Path('site/public/download')
        previous.mkdir(parents=True, exist_ok=True)
        for node in ET.fromstring(previous_feed).findall('./channel/item/enclosure'):
            url = node.attrib['url']
            if not url.startswith('https://' + host + '/download/') or not node.get(SPARKLE + 'edSignature'):
                raise SystemExit('Untrusted previous enclosure')
            for link in (url, url.removesuffix('.zip') + '.dmg'):
                with fetch(link) as stream, (previous / Path(urlsplit(link).path).name).open('xb') as output:
                    shutil.copyfileobj(stream, output)
    if publisher == 'spiral':
        from ship_channels import spiral_package
        spiral_package()
    elif publisher == 'cesura':
        from ship_channels import cesura_package
        cesura_package()
    else:
        run('scripts/package.sh', **env)
    dmg = artifact(product)
    run('xcrun', 'stapler', 'validate', dmg)
    run('spctl', '--assess', '--type', 'open', '--context', 'context:primary-signature', dmg)
    run('mac-dmg', '--check', dmg)
    if product in ('Berth', 'Ember'):
        run('scripts/make-appcast-item.sh', dmg)
        site = Path('site/public' if product == 'Berth' else 'site')
        target = enclosure(Path('dist/appcast.xml').read_bytes())['url']
        if not target.startswith('https://' + host + '/downloads/'):
            raise SystemExit('Unexpected downloads URL')
        dest = (site / urlsplit(target).path.lstrip('/')).resolve()
        if not dest.is_relative_to((site / 'downloads').resolve()):
            raise SystemExit('Unsafe download path')
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dmg, dest)
        shutil.copyfile('dist/appcast.xml', site / 'appcast.xml')
    if feed and product not in ('Mothlight', 'Pivot'):
        entry = enclosure(Path('site' if product == 'Balright' else 'dist', 'appcast.xml').read_bytes())
        if not entry['url'].startswith('https://' + host + '/'):
            raise SystemExit('Unexpected Sparkle origin')
    Path('dist/.ship-dmg.json').write_text(json.dumps({'sha': sha, 'product': product, 'sha256': digest(dmg)}))
    if publisher == 'pivot':
        run('scripts/publish-update.sh', '--dry-run')
    going_public()
    if publisher == 'spiral':
        from ship_channels import spiral_publish
        spiral_publish(sha)
    elif publisher == 'cesura':
        from ship_channels import cesura_publish
        cesura_publish(dmg)
    elif publisher == 'cf':
        run('cf', 'deploy', './public' if product == 'Berth' else '.', cwd='site')
    elif publisher == 'quire':
        dest = Path('site/public/download')
        dest.mkdir(exist_ok=True)
        for path in (dmg, dmg.with_suffix('.zip')):
            shutil.copyfile(path, dest / path.name)
        shutil.copyfile('dist/appcast.xml', 'site/public/appcast.xml')
        run('zsh', 'deploy.sh', '--production', cwd='site')
    elif publisher == 'pivot':
        run('scripts/release.sh')
        run('scripts/publish-update.sh')
        run('site/deploy.sh')
    else:
        run('scripts/' + publisher + '.sh')


def main(action, product, sha, run_id):
    if product not in CHANNELS or action not in ('publish', 'verify') or not run_id.replace('-', '').isalnum():
        raise SystemExit('Unknown release')
    root = Path.cwd()
    checkout = state_dir(root) / ('validate-mac-' + run_id)
    mark = public_mark(state_dir(root), run_id)
    if action == 'publish':
        if mark.exists():
            raise SystemExit('Release already started')
        if checkout.exists():  # an earlier try stopped before anything went public
            run('git', 'worktree', 'remove', '--force', checkout)
        run('git', 'worktree', 'add', '--detach', checkout, sha)
    os.chdir(checkout)
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() != sha:
        raise SystemExit('Expected landed commit')
    if action == 'publish':
        mark.parent.mkdir(mode=0o700, exist_ok=True)
        publish(product, sha, mark.touch)
    else:
        print(json.dumps(verify(product, sha)))


if __name__ == '__main__':
    product = sys.argv[2]
    project = CHECKOUTS.get(product, product.lower())
    if product not in CHANNELS or state_dir(Path.cwd()) != state_dir(Path.home() / 'src' / project):
        raise SystemExit('Release channel does not belong to this checkout')
    main(*sys.argv[1:])
