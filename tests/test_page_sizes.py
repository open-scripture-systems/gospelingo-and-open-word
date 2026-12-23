"""The size gate (scripts/check_sizes.py, design/README.md "The tree"): with larger text off, no page that is not a
landing page has running text over 16 px, an h1 over its tier's largest or a one-line control taller than its tier's
controls, at 1280 and 390 pixels wide, in English and Japanese. Runs on the built site (make pages) with Playwright."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
SITE = os.path.join(ROOT, 'site')

try:
    import playwright.sync_api  # noqa: F401
except ImportError:
    playwright = None


@unittest.skipUnless(playwright is not None and os.path.exists(os.path.join(SITE, 'index.html')), 'needs Playwright and the built site')
class PageSizes(unittest.TestCase):
    def test_no_page_is_bigger_than_its_tier(self):
        import check_sizes
        problems = check_sizes.check(SITE)
        self.assertEqual(problems, [], '\n' + '\n'.join(problems))


if __name__ == '__main__':
    unittest.main()
