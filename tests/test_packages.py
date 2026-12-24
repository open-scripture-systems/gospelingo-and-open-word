"""Every folder in packages/ stands alone: its own tests pass on a copy outside the repository, with nothing else on the path, and
docs/REUSE.md lists it."""
import glob, os, re, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGES = sorted(os.path.dirname(p) for p in glob.glob(os.path.join(ROOT, 'packages', '*', 'pyproject.toml')))


class Packages(unittest.TestCase):
    def test_each_package_passes_its_own_tests_alone(self):
        self.assertTrue(PACKAGES)
        for folder in PACKAGES:
            with self.subTest(os.path.basename(folder)), tempfile.TemporaryDirectory() as d:
                copy = os.path.join(d, 'package')
                shutil.copytree(folder, copy, ignore=shutil.ignore_patterns('__pycache__'))
                env = dict(os.environ, PYTHONPATH=os.path.join(copy, 'src'))
                r = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'], cwd=copy, env=env, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertRegex(r.stderr, r'Ran [1-9]\d* test')

    def test_each_package_has_a_licence_a_readme_and_a_row_in_reuse(self):
        with open(os.path.join(ROOT, 'docs', 'REUSE.md'), encoding='utf-8') as f:
            reuse = f.read()
        for folder in PACKAGES:
            name = os.path.basename(folder)
            for need in ('README.md', 'LICENSE'):
                self.assertTrue(os.path.exists(os.path.join(folder, need)), (name, need))
            self.assertIn('(../packages/%s/)' % name, reuse)

    def test_the_links_of_the_reuse_page_exist(self):
        with open(os.path.join(ROOT, 'docs', 'REUSE.md'), encoding='utf-8') as f:
            links = re.findall(r'\]\((?!https?:)([^)#]+)\)', f.read())
        self.assertTrue(links)
        for link in links:
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'docs', link)), link)


if __name__ == '__main__':
    unittest.main()
