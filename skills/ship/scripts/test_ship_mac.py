"""Run the Mac publisher in an isolated local checkout with fake signing and hosting."""
import contextlib
import io
import json
from pathlib import Path
from unittest.mock import patch

import ship_mac as mac
from ship_state import state_dir
from test_ship import GitFixture


class MacRelease(GitFixture):
    def test_verified_public_bytes_at_landed_sha_no_republish(self):
        script = self.repo / 'scripts'
        script.mkdir()
        for name, body in [('package', 'mkdir dist; printf signed >dist/Lumen.dmg'),
                           ('deploy-site', 'cp dist/Lumen.dmg live')]:
            path = script / (name + '.sh')
            path.write_text('#!/bin/sh\n' + body + '\n')
            path.chmod(0o755)
        self.git('add', 'scripts')
        self.git('commit', '-qm', 'release')
        sha = self.git('rev-parse', 'HEAD')
        original = mac.run
        def run(*args, **kw):
            if args[0] not in ('spctl', 'xcrun'):
                original(*args, **kw)
        def fetch(url):
            self.assertEqual(url, 'https://lumen.cohencool.com/downloads/Lumen.dmg')
            return io.BytesIO(Path('live').read_bytes())
        def execute(action):
            with contextlib.chdir(self.repo), contextlib.redirect_stdout(io.StringIO()) as output:
                mac.main(action, 'Lumen', sha, 'ship-test')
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
