"""Real local Git repositories and fake providers: nothing is released twice, early or unproven."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import ship
import ship_clean
import ship_release
import ship_undo
from ship_release import artifact_digests, prune, release
from ship_state import Blocked, Journal, is_secret, load_profile, locked, state_dir

PROVIDER = """import json, pathlib, sys
action, sha = sys.argv[1:]
root = pathlib.Path(__file__).parent
with (root / 'actions').open('a') as f:
    f.write(action + chr(10))
if (root / ('fail-' + action)).exists():
    print('secret diagnostics')
    sys.exit(1)
if action.startswith('verify'):
    build = root / 'build'
    print(json.dumps(dict(sha=sha, deployed=True, published=True, id=action, build=build.read_text() if build.exists() else '1')))
"""


class GitFixture(unittest.TestCase):
    """A repository on main with a local bare remote, isolated from the real Git config."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.template = Path(tmp.name)
        repo = cls.template / 'repo'
        for args in (['init', '-q', '-b', 'main', str(repo)], ['init', '-q', '--bare', '-b', 'main', str(cls.template / 'remote.git')]):
            subprocess.run(['git', *args], check=True)
        with (repo / '.git/config').open('a') as config:
            config.write('[user]\nname = T\nemail = t@example.invalid\n[commit]\ngpgsign = false\n'
                         f'[core]\nhooksPath = {repo}/none\nexcludesFile = {repo}/none\n[remote "origin"]\n'
                         'url = ../remote.git\nfetch = +refs/heads/*:refs/remotes/origin/*\n')
        (repo / 'a.txt').write_text('one\n')
        for args in (['add', '.'], ['commit', '-qm', 'initial'], ['push', '-q', 'origin', 'main']):
            subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        shutil.copytree(self.template, self.root, dirs_exist_ok=True)
        self.repo = self.root / 'repo'
        for name, value in (('SETTLE_SECONDS', 0), ('PAGE_SECONDS', 0), ('SLOTS', self.root / 'slots')):
            self.enterContext(patch.object(ship_release, name, value))

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, name='a.txt', text='two\n', push=True):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git('add', name)
        self.git('commit', '-qm', 'change ' + name)
        if push:
            self.git('push', '-q', 'origin', 'HEAD')
        return self.git('rev-parse', 'HEAD')


class ReleaseTests(GitFixture):
    def setUp(self):
        super().setUp()
        self.provider = self.root / 'provider.py'
        self.provider.write_text(PROVIDER)
        self.said = []

    def argv(self, action):
        return json.dumps([sys.executable, str(self.provider), action, '{sha}'])

    def profile(self, checks='["true"]', extra='', publish=('ios', 'android')):
        text = (f'[[checks]]\nargv={checks}\n[deploy]\nmode="command"\nargv={self.argv("worker")}\nverify={self.argv("verify-worker")}\n'
                + ''.join(f'[[publish]]\nname="{n}"\nargv={self.argv(n)}\nverify={self.argv("verify-" + n)}\n' for n in publish))
        return self.commit('ship.toml', extra + text)

    def actions(self):
        log = self.root / 'actions'
        return log.read_text().split() if log.exists() else []

    def go(self, *args, **kwargs):
        return release(self.repo, *args, say=self.said.append, **kwargs)

    def test_submit_needs_a_completed_release(self):
        self.profile(publish=('ios', 'play-production'))
        with self.assertRaises(Blocked):
            self.go(submit=True)
        self.assertEqual(self.actions(), [])

    def test_production_upload_cannot_rebuild_a_tested_app(self):
        self.commit('ship.toml', '[[checks]]\nargv=["true"]\n[[publish]]\nname="Play production"\n'
                    'argv=["python3","scripts/native_release.py","upload-production","{sha}"]\n'
                    f'verify={self.argv("verify-store")}\n')
        self.go()
        with self.assertRaisesRegex(Blocked, 'promote'):
            self.go(submit=True)
        self.assertEqual(Journal(self.repo).read()['operations'], {})

    def test_changed_test_build_blocks_submission(self):
        self.profile(publish=('ios', 'play-production'))
        self.go()
        (self.root / 'build').write_text('2')
        with self.assertRaises(Blocked):
            self.go(submit=True)
        self.assertNotIn('play-production', self.actions())

    def test_supersede_cannot_repeat_two_uncertain_uploads(self):
        self.profile()
        self.provider_fails('ios', 'verify-ios', 'android', 'verify-android')
        with self.assertRaises(Blocked):
            self.go()
        with self.assertRaises(Blocked):
            self.go(supersede=True)
        self.assertEqual([self.actions().count(k) for k in ('ios', 'android')], [1, 1])

    def test_scoped_just_check_is_not_a_receipt(self):
        self.commit('ci.toml', '[[stages]]\nname="test"\ncmd="just check"\nscope_not=["code/*"]\n')
        original = subprocess.run
        def receipt(argv, **kw):
            return subprocess.CompletedProcess(argv, 0) if argv[0] == 'ci' else original(argv, **kw)
        with patch.object(subprocess, 'run', side_effect=receipt):
            self.assertFalse(ship_release.reusable(self.repo, 'HEAD', ['just', 'check']))

    def test_parallel_groups_respect_locks_and_build_order(self):
        (self.repo / 'ci.toml').write_text(
            '[[stages]]\nname="a"\ncmd="lint"\n[[stages]]\nname="b"\ncmd="unit"\n'
            '[[stages]]\nname="c"\ncmd="build"\nlock="mac-build"\n')
        rows = [dict(argv=[cmd], cwd='.') for cmd in ['lint', 'unit', 'build', 'unit', 'bundle']]
        self.assertEqual(list(ship_release.batches(self.repo, rows)),
                         [rows[:2], [rows[2]], [rows[3]], [rows[4]]])

    def test_parallel_failure_stops_before_the_build(self):
        self.commit('ci.toml', '[[stages]]\nname="a"\ncmd="true"\n[[stages]]\nname="b"\ncmd="false"\n')
        self.profile(extra='[[checks]]\nargv=["true"]\n[[checks]]\nargv=["false"]\n')
        with self.assertRaises(Blocked):
            self.go()
        self.assertEqual(self.actions(), [])
        self.assertEqual([r['status'] for r in Journal(self.repo).read()['checks']], ['passed', 'failed (exit 1)'])

    def test_python_setup_failure_does_not_wait_for_provider(self):
        with patch.object(ship_release, 'time', wraps=ship_release.time) as clock, self.assertRaises(Blocked):
            clock.sleep.side_effect = AssertionError('retried a permanent error')
            ship_release.settle(lambda: ship_release.read_json(
                [sys.executable, '-c', 'import missing_ship_test_module'], self.repo), 60)

    def test_landing_requires_confirmed_merge_and_same_tree(self):
        sha = self.profile()
        other = self.commit(push=False)
        self.git('revert', '--no-edit', other)
        checked = self.git('rev-parse', 'HEAD')  # same tree as the squash, different commit
        self.assertNotEqual(checked, sha)
        original = subprocess.run

        def ci(argv, **kw):
            if argv == ['ci', 'ship', '--json']:
                return subprocess.CompletedProcess(argv, 0, json.dumps(report))
            return original(argv, **kw)
        with patch.object(subprocess, 'run', side_effect=ci):
            for action, head in [('merge-pending', sha), ('merge-unconfirmed', sha), ('merged', other)]:
                report = dict(action=action, dry_run=False, commit_sha=head)
                with self.assertRaises(Blocked):
                    self.go(land=True)
                self.assertEqual(self.actions(), [])
            report = dict(action='merged', dry_run=False, commit_sha=checked)
            self.assertEqual(self.go(land=True), 0)
            self.assertEqual(Journal(self.repo).read()['landed'], sha)
            self.assertEqual(Journal(self.repo).read()['checked'], checked)
            self.assertEqual(self.actions().count('worker'), 1)

    def test_unsaved_edits_stay_behind_when_landing(self):
        self.profile()
        self.git('remote', 'set-url', 'origin', str(self.root / 'remote.git'))
        self.git('switch', '-qc', 'fix')
        tip = self.commit('fix.txt', push=False)
        (self.repo / 'a.txt').write_text('mine\n')
        original = subprocess.run

        def ci(argv, **kw):
            if argv != ['ci', 'ship', '--json']:
                return original(argv, **kw)
            copy = kw['cwd']
            self.assertEqual(original(['git', 'status', '--porcelain'], cwd=copy, capture_output=True, text=True).stdout, '')
            for args in (['commit', '-q', '--allow-empty', '-m', 'main moved'], ['push', '-q', 'origin', 'HEAD:main']):
                original(['git', *args], cwd=copy, check=True)
            original(['git', 'reset', '-q', '--hard', tip], cwd=copy, check=True)
            original(['git', 'merge', '-q', '--no-ff', '--no-edit', 'origin/main'], cwd=copy, check=True)
            original(['git', 'push', '-q', 'origin', 'HEAD:main'], cwd=copy, check=True)
            head = original(['git', 'rev-parse', 'HEAD'], cwd=copy, capture_output=True, text=True).stdout.strip()
            return subprocess.CompletedProcess(argv, 0, json.dumps(dict(action='merged', dry_run=False, commit_sha=head)))
        with patch.object(subprocess, 'run', side_effect=ci):
            self.assertEqual(self.go(land=True), 0)
        self.assertEqual(self.git('rev-parse', 'HEAD'), tip)
        self.assertEqual(self.git('status', '--porcelain'), 'M a.txt')
        self.assertEqual((self.repo / 'a.txt').read_text(), 'mine\n')

    def test_releases_in_order_then_only_rechecks(self):
        sha = self.profile()
        self.assertEqual(self.go(), 0)
        # Proving one upload may overlap the next build, but the site is always proven first.
        self.assertEqual(self.actions()[:3], ['worker', 'verify-worker', 'ios'])
        self.assertEqual(sorted(self.actions()[3:]), ['android', 'verify-android', 'verify-ios'])
        self.assertEqual(self.go(sha), 0)
        self.assertEqual(sorted(self.actions()[6:]), ['verify-android', 'verify-ios', 'verify-worker'])
        self.assertIn('ALREADY OUT', '\n'.join(self.said))

    def provider_fails(self, *names, clear=False):
        for name in names:
            path = self.root / ('fail-' + name)
            path.unlink() if clear else path.touch()

    def test_failed_step_never_repeats_and_never_holds_up_the_others(self):
        self.profile()
        self.provider_fails('ios', 'verify-ios')
        with self.assertRaisesRegex(Blocked, 'not repeated'):
            self.go()
        self.assertIn('android', self.actions())
        with self.assertRaisesRegex(Blocked, 'not confirmed'):
            self.go(resume=True)
        self.assertEqual(self.actions().count('ios'), 1)
        self.provider_fails('verify-ios', clear=True)
        self.assertEqual(self.go(resume=True), 0)
        self.assertEqual([self.actions().count(a) for a in ('worker', 'ios', 'android')], [1, 1, 1])

    def test_step_that_failed_after_going_out_counts_as_done(self):
        self.profile()
        self.provider_fails('ios')  # exits 1, yet the provider shows the build
        self.assertEqual(self.go(), 0)
        self.assertEqual(self.actions().count('verify-ios'), 1)

    def test_supersede_repeats_only_the_step_that_never_went_out(self):
        self.profile()
        self.provider_fails('ios', 'verify-ios')
        with self.assertRaises(Blocked):
            self.go()
        self.provider_fails('ios', 'verify-ios', clear=True)
        self.assertEqual(self.go(supersede=True), 0)
        self.assertEqual([self.actions().count(a) for a in ('worker', 'ios', 'android')], [1, 2, 1])

    def test_newer_commit_replaces_a_stopped_release(self):
        self.profile()
        self.provider_fails('ios', 'verify-ios')
        with self.assertRaises(Blocked):
            self.go()
        self.provider_fails('ios', 'verify-ios', clear=True)
        self.commit()
        self.assertEqual(self.go(), 0)

    def test_stores_wait_for_submit_it(self):
        sha = self.profile(publish=('ios', 'play-production'))
        self.assertEqual(self.go(), 0)
        self.assertNotIn('play-production', self.actions())
        self.assertIn('WAITING    play-production: say "submit it"', self.said[-1])
        self.commit()  # landed later, never tested
        self.said.clear()
        self.assertEqual(self.go(submit=True), 0)
        self.assertEqual([self.actions().count(a) for a in ('worker', 'ios', 'play-production')], [1, 1, 1])
        self.assertEqual(Journal(self.repo).read()['landed'], sha)
        self.assertNotIn('WAITING', '\n'.join(self.said))

    def test_stopped_submission_resumes_as_a_submission(self):
        self.profile(publish=('play-production',))
        self.assertEqual(self.go(), 0)
        self.provider_fails('play-production', 'verify-play-production')
        with self.assertRaises(Blocked):
            self.go(submit=True)
        self.provider_fails('verify-play-production', clear=True)
        self.assertEqual(self.go(resume=True), 0)
        self.assertEqual(self.actions().count('play-production'), 1)

    def test_submit_without_a_store_step_says_where_to_go(self):
        self.profile()
        with self.assertRaisesRegex(Blocked, 'native.md'):
            self.go(submit=True)

    def cloud(self, *versions, page=None):
        """A fake Cloudflare whose live version is read from a list, the last one repeating."""
        seen, self.undone = list(versions), []
        fakes = {'live': lambda site: (seen.pop(0) if len(seen) > 1 else seen[0]) if site else '',
                 'site_of': lambda checkout, profile: {'kind': 'worker', 'name': 'w'},
                 'undo': lambda site: self.undone.append(site) or site['before'],
                 'http_check': page or (lambda row, sha: {})}
        for name, fake in fakes.items():
            self.enterContext(patch.object(ship_release, name, side_effect=fake))

    def with_page_check(self):
        self.profile()
        with (self.repo / 'ship.toml').open('a') as f:
            f.write('[[smoke]]\nurl="https://a.test/"\n')
        self.git('commit', '-qam', 'page check')
        self.git('push', '-q', 'origin', 'HEAD')

    def test_broken_site_is_undone_and_nothing_else_ships(self):
        def page(row, sha):
            if 'worker' in self.actions():
                raise Blocked('https://a.test/ answered 500, expected 200')
        self.cloud('old', 'new', page=page)
        self.with_page_check()
        with self.assertRaisesRegex(Blocked, 'answered 500.*last good version is live again'):
            self.go()
        self.assertEqual((self.undone[0]['before'], self.undone[0]['after']), ('old', 'new'))
        self.assertNotIn('ios', self.actions())
        self.assertEqual(Journal(self.repo).read()['phase'], 'undone')
        with self.assertRaisesRegex(Blocked, 'land a fix'):
            self.go()

    def test_mac_release_that_breaks_its_site_is_undone(self):
        def page(row, sha):
            if 'mac' in self.actions():
                raise Blocked('https://a.test/ answered 500, expected 200')
        self.cloud('old', 'new', page=page)
        self.commit('ship.toml', '[[checks]]\nargv=["true"]\n[[smoke]]\nurl="https://a.test/"\n'
                    f'[[publish]]\nname="mac"\nargv={self.argv("mac")}\nverify={self.argv("verify-mac")}\n')
        with self.assertRaisesRegex(Blocked, 'last good version is live again'):
            self.go()
        self.assertEqual(self.undone[0]['before'], 'old')

    def test_page_that_was_already_broken_is_not_blamed_on_the_release(self):
        def page(row, sha):
            raise Blocked('https://a.test/ answered 500, expected 200')
        self.cloud('old', 'new', page=page)
        self.with_page_check()
        with self.assertRaisesRegex(Blocked, 'already failing before'):
            self.go()
        self.assertEqual(self.undone, [])

    def test_deploy_that_changed_nothing_can_simply_run_again(self):
        self.cloud('old')
        self.profile()
        self.provider_fails('worker', 'verify-worker')
        with self.assertRaisesRegex(Blocked, 'did not change'):
            self.go()
        self.provider_fails('worker', 'verify-worker', clear=True)
        self.assertEqual(self.go(resume=True), 0)

    def test_third_release_waits_for_a_slot(self):
        waits = []
        with ship_release.slot(waits.append), ship_release.slot(waits.append), \
                patch.object(ship_release.time, 'sleep', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            with ship_release.slot(waits.append):
                pass
        self.assertEqual(len(waits), 1)

    def test_resume_works_after_main_moved_on(self):
        self.profile()
        self.provider_fails('ios', 'verify-ios')
        with self.assertRaises(Blocked):
            self.go()
        self.provider_fails('verify-ios', clear=True)
        self.commit()
        self.assertEqual(self.go(resume=True), 0)

    def test_first_fetch_after_remote_merge_reports_the_new_tip(self):
        previous = self.git('rev-parse', 'HEAD')
        merged = self.profile()
        # A GitHub squash advances main without updating our local tracking ref.
        self.git('update-ref', 'refs/remotes/origin/main', previous)
        self.assertEqual(ship_release.remote_tip(self.repo, 'origin', 'main'), merged)
        self.assertEqual(self.git('rev-parse', 'origin/main'), merged)

    def test_only_the_remote_main_commit_is_released(self):
        landed = self.profile()
        local = self.commit(push=False)
        for sha in (local, '0' * 40):
            with self.assertRaisesRegex(Blocked, 'ci ship'):
                self.go(sha)
        self.assertEqual(self.actions(), [])
        self.assertEqual(self.go(), 0)  # local, unlanded work is ignored
        self.assertEqual(Journal(self.repo).read()['landed'], landed)

    def test_profile_comes_from_the_landed_commit(self):
        self.profile()
        (self.repo / 'ship.toml').write_text('broken')
        self.assertEqual(self.go(), 0)

    def test_failed_check_releases_nothing_and_a_fix_can_ship(self):
        self.profile(checks='["false"]')
        with self.assertRaisesRegex(Blocked, 'Nothing was released'):
            self.go()
        self.assertEqual(self.actions(), [])
        self.profile()
        self.assertEqual(self.go(), 0)

    def test_checks_may_not_change_committed_files(self):
        self.profile(checks='["cp","ship.toml","a.txt"]')
        with self.assertRaisesRegex(Blocked, 'changed committed files'):
            self.go()

    def test_changed_provider_build_is_noticed(self):
        self.profile()
        self.go()
        (self.root / 'build').write_text('2')
        with self.assertRaisesRegex(Blocked, 'different build'):
            self.go()

    def test_outside_targets_keep_the_release_open(self):
        self.profile(extra='external_targets=["TestFlight"]\n')
        self.assertEqual(self.go(), 2)
        self.assertIn('TestFlight', self.said[-1])

    def test_output_stays_in_a_private_log(self):
        self.profile()
        self.provider_fails('worker', 'verify-worker')
        with self.assertRaises(Blocked) as caught:
            self.go()
        self.assertNotIn('secret diagnostics', str(caught.exception) + ''.join(self.said))
        log = Path(str(caught.exception).rsplit('Log: ', 1)[1])
        self.assertIn('secret diagnostics', log.read_text())
        self.assertEqual(log.stat().st_mode & 0o777, 0o600)

    def test_landing_receipt_replaces_a_second_check(self):
        self.profile(checks='["just","check"]')
        with patch.object(ship_release, 'reusable', return_value=True):
            self.assertEqual(self.go(), 0)
        self.assertIn('already passed when it landed', '\n'.join(self.said))

    def squashed(self, same=True, script='', linked=True):
        """A PR head with a receipt, squashed onto main under a new SHA."""
        self.commit('ci.toml', '[[stages]]\nname="test"\ncmd="just check"\n')
        if script:
            self.commit('scripts/publish.sh', script)
        head = self.git('commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'head')
        landed = self.git('commit-tree', 'HEAD^{tree}' if same else 'HEAD~1^{tree}', '-p', 'HEAD', '-m', 'squash')
        original = subprocess.run
        def tools(argv, **kw):
            if argv[0] == 'gh':
                return subprocess.CompletedProcess(argv, 0, head + '\n' if linked else '', '')
            if argv[0] == 'ci':
                return subprocess.CompletedProcess(argv, 0 if argv[2] == head else 2)
            return original(argv, **kw)
        with patch.object(subprocess, 'run', side_effect=tools):
            return ship_release.reusable(self.repo, landed, ['ci', 'check'], '' if linked else head)

    def test_receipt_survives_a_squash_merge(self):
        self.assertTrue(self.squashed())

    def test_receipt_counts_before_github_links_the_squash(self):
        self.assertTrue(self.squashed(linked=False))

    def test_receipt_for_other_files_does_not_count(self):
        self.assertFalse(self.squashed(same=False))

    def test_publisher_that_reads_the_landed_receipt_still_gets_one(self):
        self.assertFalse(self.squashed(script='ci status "$sha"\n'))

    def test_receipt_is_not_reused_when_the_check_builds_what_ships(self):
        self.profile(checks='["just","check"]', extra='artifacts=["a.txt"]\n')
        with patch.object(ship_release, 'reusable', return_value=True) as receipt, self.assertRaises(Blocked):
            self.go()
        receipt.assert_not_called()

    def test_a_slow_provider_is_waited_for(self):
        self.profile()
        (self.root / 'fail-verify-worker').touch()
        def arrive(seconds):
            if seconds >= 1:  # subprocess also sleeps, in tiny steps, while a command runs
                (self.root / 'fail-verify-worker').unlink(missing_ok=True)
        with patch.object(ship_release, 'SETTLE_SECONDS', 60), patch.object(ship_release.time, 'sleep', side_effect=arrive):
            self.assertEqual(self.go(), 0)
        self.assertEqual(self.actions()[:3], ['worker', 'verify-worker', 'verify-worker'])

    def test_old_release_copies_go_but_their_edits_are_kept(self):
        self.profile()
        self.go()
        first = Path(Journal(self.repo).read()['validation_checkout'])
        (first / 'a.txt').write_text('counter\n')
        self.commit()
        self.go()
        self.assertFalse(first.exists())
        self.assertIn('+counter', (state_dir(self.repo) / 'runs' / (first.name + '.patch')).read_text())
        self.assertTrue(Path(Journal(self.repo).read()['validation_checkout']).is_dir())

    def test_prune_leaves_other_worktrees_alone(self):
        for path in (self.root / 'validate-mine', state_dir(self.repo) / 'held-98'):
            self.git('worktree', 'add', '-q', '--detach', str(path))
        self.assertEqual(prune(self.repo, 'x'), [])

    def test_one_release_at_a_time_across_worktrees(self):
        self.profile()
        other = self.root / 'other'
        self.git('worktree', 'add', '-q', '--detach', str(other))
        with locked(self.repo), self.assertRaisesRegex(Blocked, 'another release'):
            release(other)


class BuildTests(GitFixture):
    """Exercise real Git, handoff and journals with a local compiler fixture and stubbed provider and scan."""
    def setUp(self):
        super().setUp()
        import ship_build
        self.builder = ship_build
        self.compiler = self.root / 'ci'
        self.compiler.write_text(f'#!{sys.executable}\n' + """
from pathlib import Path
import json, subprocess, sys
assert sys.argv[1:] == ['check', '--force', '--no-cache', '--in-place', '--json']
def rev(ref):
    return subprocess.check_output(['git', 'rev-parse', ref], text=True).strip()
out = Path('.cloudflare/output/v1')
out.mkdir(parents=True)
(out / 'config.json').write_text('{}')
Path('external').write_text('today')
print(json.dumps(dict(passed=True, commit_sha=rev('HEAD'), tree_sha=rev('HEAD^{tree}'),
                      stages=[dict(name='build', status='pass', exit_code=0)])))
""")
        self.compiler.chmod(0o700)
        self.enterContext(patch.dict(ship_build.os.environ, PATH=str(self.root) + ':' + ship_build.os.environ['PATH']))
        self.tools = self.enterContext(patch.object(ship_build, 'inputs', return_value='tools'))
        self.enterContext(patch.object(ship_build, 'check_cli'))
        self.scan = self.enterContext(patch.object(ship_build, 'scan_artifacts'))
        self.deploy = self.enterContext(patch.object(ship_release, 'execute', return_value='passed'))
        self.sha = self.commit('ship.toml', f'''artifacts = [".cloudflare/output"]
ci_build = ["build"]
generated = {{argv = ["{sys.executable}", "-c", "open('external','w').write('today')"], path = "external"}}
[deploy]
mode = "command"
argv = ["cf", "deploy", "--prebuilt", "--message", "{{sha}}"]
verify = ["true"]
''')
        self.report = self.builder.prepare(self.repo, self.sha)
        self.enterContext(patch.object(ship_release, 'read_json', side_effect=lambda *a: {'sha': self.sha, 'deployed': True}))
        self.ready = state_dir(self.repo) / 'prepared' / 'ready'
        self.receipt = self.ready / 'receipt.json'
        self.record = json.loads(self.receipt.read_text())
        self.rebuild = self.enterContext(patch.object(ship_build, 'prepare', wraps=ship_build.prepare))

    def go(self):
        return release(self.repo, self.sha, say=lambda line: None)

    def test_squash_reuses_only_output_and_never_overwrites_release_state(self):
        self.assertFalse(Journal(self.repo).read())
        self.deploy.assert_not_called()
        source = self.sha
        self.git('commit', '--allow-empty', '-qm', 'same tree')
        self.git('push', '-q', 'origin', 'HEAD')
        self.sha = self.git('rev-parse', 'HEAD')
        self.assertEqual(self.go(), 0)
        self.rebuild.assert_not_called()
        self.scan.assert_called_once()
        self.deploy.assert_called_once()
        self.assertEqual(self.deploy.call_args.args[0][-1], self.sha)
        data = Journal(self.repo).read()
        self.assertEqual(data['built_from'], source)
        self.assertEqual(data['validated_sha'], self.sha)

    def test_prebuilt_worker_query_uses_landed_script_without_loading_project_config(self):
        journal = Journal(self.repo)
        journal.data = {'sha': self.sha, 'ci_tree': self.record['ci_tree'], 'run_id': 'example'}
        row = {'verify': ['node', 'scripts/release-status.mjs', '{sha}']}
        with patch.object(ship_release, 'read_json', return_value={'sha': self.sha, 'deployed': True}) as read:
            ship_release.confirmed(self.repo, row, journal, 'deploy')
        argv, cwd, _ = read.call_args.args
        self.assertEqual(argv, ['node', str(self.repo / 'scripts/release-status.mjs'), self.sha])
        self.assertEqual(cwd, Path.home())

    def test_failed_recheck_invalidates_the_previous_build(self):
        self.compiler.write_text('#!/bin/sh\nexit 1\n')
        with self.assertRaises(Blocked):
            self.builder.prepare(self.repo, self.sha)
        self.assertFalse(self.receipt.exists())
        with self.assertRaises(Blocked):
            self.go()
        self.deploy.assert_not_called()

    def test_foreign_source_rebuilds(self):
        self.receipt.write_text(json.dumps(dict(self.record, source=self.git('rev-parse', 'HEAD~1'))))
        self.go()
        self.rebuild.assert_called_once()

    def test_symlink_in_output_rebuilds(self):
        (self.ready / 'output/bad').symlink_to(self.root / 'ci')
        self.go()
        self.rebuild.assert_called_once()

    def test_missing_receipt_rebuilds(self):
        self.receipt.unlink()
        self.go()
        self.rebuild.assert_called_once()

    def test_changed_tree_rebuilds(self):
        self.sha = self.commit()
        self.go()
        self.rebuild.assert_called_once()

    def test_changed_toolchain_rebuilds(self):
        self.tools.return_value = 'different'
        self.go()
        self.rebuild.assert_called_once()

    def test_changed_external_data_rebuilds(self):
        self.receipt.write_text(json.dumps(dict(self.record, generated='yesterday')))
        self.go()
        self.rebuild.assert_called_once()

    def test_tampered_artifact_rebuilds(self):
        (self.ready / 'output/v1/config.json').write_text('bad')
        self.go()
        self.rebuild.assert_called_once()

    def test_missing_gate_and_failure_cannot_deploy(self):
        self.receipt.write_text(json.dumps(dict(self.record, checks=[])))
        self.compiler.write_text('#!/bin/sh\nexit 1\n')
        with self.assertRaises(Blocked):
            self.go()
        self.deploy.assert_not_called()

    def test_expired_receipt_rebuilds(self):
        self.receipt.write_text(json.dumps(dict(self.record, built_at=0)))
        self.go()
        self.rebuild.assert_called_once()

    def test_partial_ci_proof_is_rejected(self):
        for status in ('cached', 'skipped', 'fail'):
            self.report['stages'][0]['status'] = status
            with self.assertRaises(Blocked):
                self.builder.gates(self.report, load_profile(self.repo), self.sha, self.record['ci_tree'])

    def test_artifact_changed_during_provider_read_stops_before_intent(self):
        def corrupt(site):
            root = Path(Journal(self.repo).read()['validation_checkout'])
            (root / '.cloudflare/output/v1/config.json').write_text('changed')
            return 'previous'
        with patch.object(ship_release, 'live', side_effect=corrupt), self.assertRaises(Blocked):
            self.go()
        self.deploy.assert_not_called()
        self.assertFalse(Journal(self.repo).read()['operations'])


class ProfileTests(GitFixture):
    def load(self, text):
        (self.repo / 'ship.toml').write_text(text)
        return load_profile(self.repo)

    def test_rejects_unsafe_rows(self):
        for text, why in (('[[publish]]\nargv=["up"]\n', 'verify'), ('[[checks]]\nargv=["x"]\ncwd="../out"\n', 'escapes'),
                          ('[[checks]]\nargv=["cat",".env"]\n', 'protected'), ('[[checks]]\nargv=["asc","--submit"]\n', 'publish row'),
                          ('surprise=1\n', 'unknown'), ('[deploy]\nmode="cloudflare"\n', 'none or command'),
                          ('[deploy]\nmode="command"\nargv=["x"]\n', 'verify'), ('[[smoke]]\nurl="https://a"\nstatus="200"\n', 'smoke')):
            with self.subTest(text), self.assertRaisesRegex(Blocked, why):
                self.load(text)

    def test_submission_is_allowed_where_it_is_verified(self):
        self.assertTrue(self.load('[[publish]]\nargv=["asc","--submit"]\nverify=["status"]\n')['publish'])

    def test_old_integration_field_and_private_profile_still_load(self):
        self.assertEqual(self.load('integration="direct"\nmac="Lumen"\n')['publish'][0]['name'], 'Lumen Mac + site')
        (self.repo / 'ship.toml').unlink()
        self.assertEqual(load_profile(self.repo), {})
        state_dir(self.repo).mkdir()
        (state_dir(self.repo) / 'profile.toml').write_text('[[checks]]\nargv=["true"]\n')
        self.assertTrue(load_profile(self.repo)['checks'])

    def test_secret_names(self):
        for name, secret in (('.env', True), ('app/.env.local', True), ('.env.example', False), ('k.p8', True),
                             ('src/Password.swift', False), ('passwords.csv', True)):
            self.assertEqual(is_secret(name), secret, name)

    def test_artifact_changes_and_links_are_caught(self):
        file = self.repo / 'dist/app.js'
        file.parent.mkdir()
        file.write_text('first')
        first = artifact_digests(self.repo, ['dist'])
        file.write_text('second')
        self.assertNotEqual(first, artifact_digests(self.repo, ['dist']))
        (self.repo / 'dist/link').symlink_to('/etc/hosts')
        with self.assertRaisesRegex(Blocked, 'symlink'):
            artifact_digests(self.repo, ['dist'])


class PlanTests(GitFixture):
    def plan(self, merged=()):
        def pulls(repo, state):
            return [{'number': 1, 'headRefOid': s} for s in merged] if state == 'merged' else []
        with patch.object(ship, 'pull_requests', side_effect=pulls):
            return '\n'.join(ship.plan(self.repo))

    def branch(self, name, file, text):
        self.git('switch', '-qc', name, 'main')
        sha = self.commit(file, text, push=False)
        self.git('switch', '-q', 'main')
        return sha

    def test_missing_pr_evidence_is_not_an_empty_list(self):
        with patch.object(ship, 'ask', return_value=None), patch.object(ship, 'git', return_value='https://github.com/example/test'), self.assertRaises(Blocked):
            ship.pull_requests(self.repo, 'open')

    def test_failed_status_is_not_clean(self):
        with patch.object(ship, 'ask', return_value=None), self.assertRaises(Blocked):
            ship.edits({'path': self.repo, 'missing': False})

    def test_no_cleanup_or_merged_query_when_only_main_exists(self):
        with patch.object(ship, 'pull_requests', return_value=[]) as pulls:
            self.assertNotIn('--clean', '\n'.join(ship.plan(self.repo)))
        pulls.assert_called_once_with(self.repo, 'open')

    def test_unfetched_draft_is_not_ready(self):
        draft = dict(number=1, headRefName='fork', headRefOid='a' * 40, isDraft=True)
        with patch.object(ship, 'pull_requests', side_effect=lambda repo, state: [draft] if state == 'open' else []):
            text = '\n'.join(ship.plan(self.repo))
        self.assertIn('READY TO LAND\n  nothing', text)
        self.assertIn('draft', text)
        self.assertNotIn('NEXT: land', text)

    def test_action_required_blocks_landing(self):
        pr = dict(number=1, isDraft=False, statusCheckRollup=[{'conclusion': 'ACTION_REQUIRED'}])
        self.assertTrue(ship.why_wait({'subject': 'finished'}, 'clean', pr, None, 0, 'main'))

    def test_changes_requested_blocks_landing(self):
        pr = dict(number=1, isDraft=False, reviewDecision='CHANGES_REQUESTED')
        self.assertTrue(ship.why_wait({'subject': 'finished'}, 'clean', pr, None, 0, 'main'))

    def test_validation_failure_has_a_next_step(self):
        sha = self.commit('ship.toml', '[[checks]]\nargv=["false"]\n[[publish]]\nargv=["up"]\nverify=["ok"]\n')
        Journal(self.repo).save(landed=sha, phase='validating', operations={})
        self.assertIn('NEXT: ship.py --resume', self.plan())

    def test_stale_fetch_blocks_planning(self):
        self.git('remote', 'set-url', 'origin', '../missing.git')
        with self.assertRaises(Blocked):
            self.plan()

    def test_removed_checkout_page_triggers_price_review(self):
        self.commit('shop.html', '<p>Checkout price</p>')
        self.git('rm', 'shop.html')
        self.assertIn('price check', self.plan())

    def test_clean_source_repo(self):
        text = self.plan()
        self.assertIn('source only', text)
        self.assertIn('NEXT: nothing to ship', text)

    def test_finds_every_kind_of_unlanded_work_without_touching_it(self):
        self.branch('fresh', 'b.txt', 'b')
        side = self.root / 'side'
        self.git('worktree', 'add', '-q', '--detach', str(side))
        (side / 'loose.txt').write_text('x')
        (self.repo / '.env').write_text('K=v')
        before = self.git('status', '--porcelain')
        text = self.plan()
        self.assertRegex(text, r'fresh \w{8}: 1 commit')
        self.assertIn('1 uncommitted file(s), detached', text)
        self.assertIn('leave out .env', text)
        self.assertIn("NEXT: commit this chat's edits, then ci ship", text)
        self.assertEqual(self.git('status', '--porcelain'), before)

    def test_squash_merged_branches_are_not_shipped_again(self):
        self.branch('squashed', 'b.txt', 'b')
        self.commit('other.txt', 'x')
        self.commit('b.txt', 'b')
        rewritten = self.branch('rewritten', 'c.txt', 'old')
        self.commit('c.txt', 'new')
        text = self.plan(merged=[rewritten])
        self.assertNotIn('rewritten', text)
        self.assertNotIn('squashed', text)
        self.assertIn('nothing to ship', text)

    def test_conflicting_branch_is_named(self):
        self.branch('clash', 'a.txt', 'mine\n')
        self.commit('a.txt', 'theirs\n')
        self.assertIn('conflicts with main', self.plan())

    def test_unfinished_branch_is_left_behind_with_a_reason(self):
        self.git('switch', '-qc', 'half', 'main')
        (self.repo / 'b.txt').write_text('b')
        self.git('add', '.')
        self.git('commit', '-qm', 'WIP: half a feature')
        self.git('switch', '-q', 'main')
        text = self.plan()
        self.assertIn('READY TO LAND\n  nothing', text)
        self.assertRegex(text, r'LEAVE BEHIND, and say so\n  half: last commit says')

    def test_release_copies_are_not_work(self):
        path = state_dir(self.repo) / 'validate-ship-1'
        self.git('worktree', 'add', '-q', '--detach', str(path))
        (path / 'new.txt').write_text('x')
        self.assertNotIn('uncommitted', self.plan())

    def test_price_change_asks_for_the_right_checks(self):
        self.commit('site/index.html', '<a href="/checkout">Pricing</a>\n')
        self.commit('ship.toml', '[[checks]]\nargv=["true"]\n[[publish]]\nname="Site"\nargv=["up"]\nverify=["ok"]\n')
        Journal(self.repo).save(landed=self.git('rev-parse', 'HEAD~2'), phase='complete', operations={})
        text = self.plan()
        self.assertIn('2 commit(s) landed since', text)
        self.assertIn('first-visitor test', text)
        self.assertIn('price check', text)
        self.assertIn('NEXT: ship.py --landed', text)
        self.commit('docs/pricing.md', 'price\n')
        Journal(self.repo).save(landed=self.git('rev-parse', 'HEAD~1'))
        self.assertNotIn('BEFORE RELEASE', self.plan())

    def test_stopped_release_comes_first(self):
        self.commit('ship.toml', '[[checks]]\nargv=["true"]\n[[publish]]\nname="TV"\nargv=["up"]\nverify=["ok"]\n')
        journal = Journal(self.repo)
        journal.save(landed=self.git('rev-parse', 'HEAD'), phase='releasing', run_id='ship-1')
        journal.intent('publish-0')
        text = self.plan()
        self.assertIn('publish-0 unconfirmed', text)
        self.assertIn('NEXT: ship.py --resume', text)

    def test_private_file_in_a_public_folder_is_flagged(self):
        self.commit('wrangler.jsonc', '{"name":"x","assets":{"directory":"./public"}}')
        self.commit('public/index.html', 'hi')
        self.assertNotIn('goes public', self.plan())
        (self.repo / 'public/.dev.vars').write_text('K=v')
        self.assertIn('public/.dev.vars', self.plan())


class CleanTests(GitFixture):
    def work_folder(self, name, landed=True):
        path = self.root / name
        self.git('worktree', 'add', '-q', '-b', name, str(path))
        (path / (name + '.txt')).write_text(name)
        for args in (['add', '.'], ['commit', '-qm', name]):
            subprocess.run(['git', '-C', str(path), *args], check=True)
        if landed:
            self.commit(name + '.txt', name)  # as a squash merge leaves it
        return path

    def clean(self, idle=0, busy=()):
        said = []
        with patch.object(ship, 'pull_requests', return_value=[]), patch.object(ship_clean, 'IDLE', idle), \
                patch.object(ship_clean, 'busy_folders', return_value=list(busy)):
            s = ship.look(self.repo)
            ship_clean.clean_up(self.repo, 'main', s['landed'], s['trees'], said.append)
        return '\n'.join(said)

    def test_only_landed_quiet_folders_go_and_can_come_back(self):
        done, unlanded, unsaved, private = (self.work_folder(n, n != 'unlanded') for n in ('done', 'unlanded', 'unsaved', 'private'))
        (unsaved / 'note.txt').write_text('x')
        (self.repo / '.git/info').mkdir(exist_ok=True)
        (self.repo / '.git/info/exclude').write_text('*.local\nnode_modules\n')
        (private / 'notes.local').write_text('only copy')
        (done / 'node_modules').mkdir()
        (done / 'node_modules/x').write_text('x')
        sha = self.git('rev-parse', 'done')
        said = self.clean()
        self.assertFalse(done.exists())
        self.assertTrue(unlanded.exists() and unsaved.exists() and private.exists())
        self.assertIn('removed 1 merged branch(es): done', said)
        self.assertIn('kept unsaved: has unsaved edits', said)
        self.assertIn('kept private: holds a file Git ignores: notes.local', said)
        self.assertNotIn('unlanded', said)
        self.assertIn(sha, (state_dir(self.repo) / 'removed-branches.txt').read_text())

    def test_folder_in_use_or_used_today_stays(self):
        path = self.work_folder('done')
        self.assertIn('used in the last day', self.clean(idle=86400))
        self.assertIn('in use', self.clean(busy=[path / 'src']))
        self.assertTrue(path.exists())

    def test_branch_that_advanced_during_cleanup_stays(self):
        self.git('branch', 'done')
        with patch.object(ship, 'pull_requests', return_value=[]):
            plan = ship.look(self.repo)
        self.git('switch', '-q', 'done')
        new = self.commit(push=False)
        self.git('switch', '-q', 'main')
        ship_clean.clean_up(self.repo, 'main', plan['landed'], plan['trees'], lambda _: None)
        self.assertEqual(self.git('rev-parse', 'done'), new)

    def test_current_branch_and_main_stay(self):
        self.git('switch', '-qc', 'here')
        self.assertEqual(self.clean(), '')


class UndoTests(unittest.TestCase):
    def test_goes_back_only_when_this_release_is_still_live(self):
        site = {'kind': 'worker', 'name': 'w', 'before': 'old', 'after': 'new'}
        state = {'live': 'new'}

        def cf(*args):
            if args[2] == 'create':
                state['live'] = json.loads(args[-1])[0]['version_id']
            return {'deployments': [{'versions': [{'version_id': state['live']}]}]}
        with patch.object(ship_undo, 'cf', side_effect=cf):
            self.assertEqual(ship_undo.undo(site), 'old')
            state['live'] = 'someone-else'
            with self.assertRaisesRegex(Blocked, 'deployed again'):
                ship_undo.undo(site)
            self.assertEqual(state['live'], 'someone-else')
        for bad in ({}, {**site, 'after': 'old'}, {**site, 'before': ''}):
            with self.assertRaisesRegex(Blocked, 'no earlier'):
                ship_undo.undo(bad)


class CommandTests(GitFixture):
    def run_ship(self, *args):
        return subprocess.run([sys.executable, ship.__file__, *args], cwd=self.repo, capture_output=True, text=True)

    def test_exit_codes_and_old_spelling(self):
        self.assertEqual(self.run_ship('--all', '--plan-only').returncode, 0)
        blocked = self.run_ship('--landed')
        self.assertEqual(blocked.returncode, 1)
        self.assertIn('BLOCKED: no ship.toml', blocked.stdout)
        for args in (['--landed', '--plan-only'], ['--landed', 'abc'], ['--supersede'], ['--apply'], ['--submit', '--undo']):
            self.assertEqual(self.run_ship(*args).returncode, 2, args)


if __name__ == '__main__':
    unittest.main()
