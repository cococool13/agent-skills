"""Run the Mac publisher in an isolated local checkout with fake signing and hosting."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import ship_channels
import ship_mac as mac
import ship_release
from ship_release import release
from ship_state import Blocked, state_dir
from test_ship import GitFixture


class MacRelease(GitFixture):
    def test_verified_public_bytes_at_landed_sha_no_republish(self):
        script = self.repo / 'scripts'
        script.mkdir()
        for name, body in [('package', 'mkdir dist; printf signed >dist/Skel.dmg'),
                           ('deploy-site', 'cp dist/Skel.dmg live')]:
            path = script / (name + '.sh')
            path.write_text('#!/bin/sh\n' + body + '\n')
            path.chmod(0o755)
        self.git('add', 'scripts')
        self.git('commit', '-qm', 'release')
        sha = self.git('rev-parse', 'HEAD')
        original = mac.run
        def run(*args, **kw):
            if args[0] not in ('spctl', 'xcrun', 'mac-dmg'):
                original(*args, **kw)
        def fetch(url):
            self.assertEqual(url, 'https://lumen.cohencool.com/downloads/Skel.dmg')
            return io.BytesIO(Path('live').read_bytes())
        def execute(action):
            with contextlib.chdir(self.repo), contextlib.redirect_stdout(io.StringIO()) as output:
                mac.main(action, 'Skel', sha, 'ship-test')
            if action == 'verify':
                return json.loads(output.getvalue())
        with patch.object(mac, 'run', side_effect=run), patch.object(mac, 'fetch', side_effect=fetch):
            execute('publish')
            self.assertEqual(execute('verify')['sha'], sha)
            self.assertTrue(execute('verify')['published'])
            with self.assertRaises(SystemExit):
                execute('publish')
            (state_dir(self.repo) / 'validate-mac-ship-test/live').write_bytes(b'old')
            with self.assertRaises(SystemExit):
                execute('verify')
        self.assertEqual(self.git('status', '--porcelain'), '')

    def lumen(self, package, deploy):
        """Release a fake Skel whose two scripts are these shell lines."""
        for name, body in (('package', 'mkdir -p dist; printf signed >dist/Skel.dmg; ' + package), ('deploy-site', deploy)):
            path = self.repo / 'scripts' / (name + '.sh')
            path.parent.mkdir(exist_ok=True)
            path.write_text(f'#!/bin/sh\n{body}\n')
            path.chmod(0o755)
        (self.repo / 'ship.toml').write_text('mac="Skel"\n[[checks]]\nargv=["true"]\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'release')
        self.git('push', '-q', 'origin', 'HEAD')
        original = mac.run
        def run(*args, **kw):
            if args[0] not in ('spctl', 'xcrun', 'mac-dmg'):
                original(*args, **kw)
        def execute(argv, cwd, timeout, log):
            if not any(a.endswith('/ship_mac.py') for a in argv):
                return 'passed'
            try:
                with contextlib.chdir(cwd):
                    mac.main(*argv[2:])
                return 'passed'
            except (subprocess.CalledProcessError, SystemExit) as exc:
                return f'failed ({exc})'
        for target, name, fake in ((mac, 'run', run), (ship_release, 'execute', execute),
                                   (ship_release, 'pages', lambda *a: []),
                                   (ship_release, 'read_json', lambda *a: {'sha': self.git('rev-parse', 'HEAD'), 'published': True}
                                    if (self.root / 'live').exists() else {})):
            self.enterContext(patch.object(target, name, side_effect=fake))

    def test_failure_while_packaging_can_simply_run_again(self):
        self.lumen(f'test -e {self.root}/key', f'echo x >>{self.root}/live')
        with self.assertRaisesRegex(Blocked, 'before anything went public'):
            release(self.repo, say=lambda _: None)
        (self.root / 'key').touch()
        self.assertEqual(release(self.repo, resume=True, say=lambda _: None), 0)
        self.assertEqual((self.root / 'live').read_text(), 'x\n')

    def test_failure_while_publishing_is_never_repeated(self):
        self.lumen('true', f'echo x >>{self.root}/tried; false')
        for resume in (False, True):
            with self.assertRaises(Blocked) as caught:
                release(self.repo, resume=resume, say=lambda _: None)
            self.assertNotIn('before anything went public', str(caught.exception))
        self.assertEqual((self.root / 'tried').read_text(), 'x\n')

    def test_live_download_does_not_hide_a_failed_site_deploy(self):
        self.lumen('true', f'cp dist/Skel.dmg {self.root}/live; echo x >>{self.root}/tried; false')
        with patch.object(mac, 'fetch', side_effect=lambda url: (self.root / 'live').open('rb')):
            with self.assertRaisesRegex(Blocked, 'a later step did not run'):
                release(self.repo, say=lambda _: None)
            release(self.repo, resume=True, say=lambda _: None)
        self.assertEqual((self.root / 'tried').read_text(), 'x\n')

    def test_signed_feed_must_match_current_local_release(self):
        with contextlib.chdir(self.repo):
            Path('dist').mkdir()
            Path('dist/Aftersay.dmg').write_bytes(b'file')
            Path('dist/.ship-dmg.json').write_text(json.dumps({
                'sha': 'abc', 'product': 'Aftersay', 'sha256': mac.digest(Path('dist/Aftersay.dmg'))}))
            feed = (b'<rss xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle">'
                    b'<channel><item><enclosure length="4" sparkle:edSignature="current" '
                    b'url="https://aftersay.cohencool.workers.dev/download/Aftersay.dmg"/>'
                    b'</item></channel></rss>')
            Path('dist/appcast.xml').write_bytes(feed)
            with patch.object(mac, 'fetch', side_effect=[io.BytesIO(b'file'), io.BytesIO(feed),
                                                        io.BytesIO(b'file'), io.BytesIO(feed.replace(b'current', b'old'))]):
                self.assertTrue(mac.verify('Aftersay', 'abc')['published'])
                with self.assertRaises(SystemExit):
                    mac.verify('Aftersay', 'abc')

    def test_cesura_uploads_name_their_file_type(self):
        with patch.object(ship_channels, 'run') as run, patch.object(ship_channels, 'verify_bytes'):
            ship_channels.cesura_publish(Path('dist/Cesura-1.2.3.dmg'))
        puts = [c.args for c in run.call_args_list if 'put' in c.args]
        self.assertEqual({a[5].rsplit('.', 1)[1]: a[a.index('--content-type') + 1] for a in puts},
                         {'dmg': 'application/x-apple-diskimage', 'zip': 'application/zip'})
