"""Staging pushes with a kept copy of the staging repo: the preview folder is carried over and only changed files are sent.
Git only, on local repositories; no network."""
import os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import ship_site  # noqa: E402

GIT = ['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid']


def git(*a, cwd):
    return subprocess.run([*GIT, *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class StagePushTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.server = os.path.join(self.tmp, 'server.git')
        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', self.server], check=True)
        self.old = os.environ.get('OWS_SITE_CACHE')

    def tearDown(self):
        if self.old is None:
            os.environ.pop('OWS_SITE_CACHE', None)
        else:
            os.environ['OWS_SITE_CACHE'] = self.old
        shutil.rmtree(self.tmp, ignore_errors=True)

    def site(self, name, changed=(), preview=False):
        d = os.path.join(self.tmp, name)
        os.makedirs(os.path.join(d, 'data'))
        for i in range(120):
            with open(os.path.join(d, 'data', 'f%03d.txt' % i), 'w') as f:
                f.write(('line %d of the site\n' % i) * 40 + ('changed in %s\n' % name if i in changed else ''))
        if preview:
            os.makedirs(os.path.join(d, 'preview', 'sent-to-someone'))
            with open(os.path.join(d, 'preview', 'sent-to-someone', 'page.txt'), 'w') as f:
                f.write('a preview a person was sent\n')
        git('init', '-q', '-b', 'main', cwd=d)
        return d

    def own_objects(self, d):
        return int(dict(l.split(': ') for l in git('count-objects', '-v', cwd=d).splitlines())['count'])

    def test_previews_are_kept_and_only_changes_are_sent(self):
        first = self.site('first', preview=True)
        git('add', '-A', cwd=first); git('commit', '-q', '-m', 'first staging', cwd=first)
        git('push', '-q', 'file://' + self.server, 'main', cwd=first)
        os.environ['OWS_SITE_CACHE'] = os.path.join(self.tmp, 'kept')
        for name, changed in (('second', (3, 77)), ('third', (5,))):  # the copy is made on the first run, fetched on the next
            live = self.site(name, changed=changed)
            pushed = ship_site.push_stage(live, 'abcdef1234', repo='file://' + self.server)
            self.assertEqual(git('rev-parse', 'main', cwd=self.server), pushed)
            self.assertEqual(git('rev-list', '--count', 'main', cwd=self.server), '1')  # staging never grows a history
            self.assertIn('preview/sent-to-someone/page.txt', git('ls-tree', '-r', '--name-only', 'main', cwd=self.server))
            self.assertIn('changed in ' + name, git('show', 'main:data/f%03d.txt' % changed[0], cwd=self.server))
            # the 120 files staging already had were not written again: only the changed files, their folders and the commit
            self.assertLess(self.own_objects(live), 12, name)

    def test_without_a_kept_copy_the_whole_site_is_sent_as_before(self):
        os.environ.pop('OWS_SITE_CACHE', None)
        live = self.site('plain')
        pushed = ship_site.push_stage(live, 'abcdef1234', repo='file://' + self.server)
        self.assertEqual(git('rev-parse', 'main', cwd=self.server), pushed)
        self.assertGreater(self.own_objects(live), 100)


class WorkFolderTests(unittest.TestCase):
    def test_the_copy_of_the_site_is_gone_after_a_run_also_a_failed_one_and_a_dry_run_keeps_it(self):
        with tempfile.TemporaryDirectory() as top:
            def left(call, end=''):
                code = ("import sys, os; sys.path.insert(0, %r); import ship_site; d = ship_site.work_folder(%s); "
                        "open(os.path.join(d, 'page'), 'w').close(); %s") % (os.path.join(ROOT, 'scripts'), call, end)
                subprocess.run([sys.executable, '-c', code], env=dict(os.environ, TMPDIR=top), capture_output=True)
                return [d for d in os.listdir(top) if d.startswith('ows-ship-')]
            self.assertEqual(left(''), [])
            self.assertEqual(left('', "sys.exit('the push failed')"), [])
            self.assertEqual(len(left('keep=True')), 1)


class PagesWorkflowTests(unittest.TestCase):
    def test_upload_and_deploy_are_separate_jobs(self):
        """deploy-pages in the same job as the upload can find no artifact (actions/deploy-pages#451): two jobs."""
        wf = ship_site.PAGES_WORKFLOW
        build, deploy = wf.index('\n  build:\n'), wf.index('\n  deploy:\n')
        self.assertLess(build, wf.index('upload-pages-artifact'))
        self.assertLess(wf.index('upload-pages-artifact'), deploy)
        self.assertLess(deploy, wf.index('deploy-pages@'))
        self.assertIn('needs: build', wf[deploy:])


if __name__ == '__main__':
    unittest.main()
