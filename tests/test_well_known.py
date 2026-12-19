"""The domain-check files outside services read from /.well-known/ (Kentaro, 2026-12-17: Discord "Connect your Domain")."""
import os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class WellKnown(unittest.TestCase):
    def test_the_discord_file_is_one_line_with_the_token(self):
        body = open(os.path.join(ROOT, 'frontends', 'well-known', 'discord'), encoding='utf8').read()
        self.assertEqual(body, 'dh=4c52f175189a1c9c3ff61f7bd792b78895191977\n')

    def test_the_build_copies_the_folder_and_keeps_nojekyll(self):
        src = open(os.path.join(ROOT, 'scripts', 'build_site.py'), encoding='utf8').read()
        self.assertIn("os.path.join(SITE, '.well-known')", src)
        self.assertIn("'.nojekyll'", src)


if __name__ == '__main__':
    unittest.main()
