"""The tree of the design system (design/README.md, "The tree"): every built page of the design system names exactly one
tier on <html> and carries that tier's tokens, and every folder of frontends/home and every tool has a tier."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import site_parts  # noqa: E402

SITE = os.path.join(ROOT, 'site')


class Tiers(unittest.TestCase):
    def test_every_tier_has_its_file_and_the_map_has_no_folder_twice(self):
        folders = [f for fs in site_parts.TIERS.values() for f in fs]
        self.assertEqual(len(folders), len(set(folders)))
        for t in ('landing', 'product', 'tool', 'project'):
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'design', 'tiers', t + '.css')), t)
            self.assertIn('html.ows-tier-%s' % t, site_parts.TIER_STYLE[t])

    def test_tool_pages_are_dense_and_larger_text_grows_them_less(self):
        tool = site_parts.TIER_STYLE['tool']
        self.assertIn('--fs-body: 15px', tool)
        self.assertIn('--ctl: 34px', tool)
        self.assertIn('--ows-big-zoom: 1.15', tool)

    def test_the_shared_tool_chrome_sizes_h1_from_the_tier(self):
        src = open(os.path.join(ROOT, 'scripts', 'build_site.py'), encoding='utf8').read()
        self.assertIn('h1 { font-size: var(--fs-h1) !important', src)
        self.assertNotIn('clamp(30px, 5vw, 46px) !important', src)

    @unittest.skipUnless(os.path.exists(os.path.join(SITE, 'index.html')), 'needs the built site (make pages)')
    def test_every_built_page_names_one_tier(self):
        seen = {}
        for top, _dirs, files in os.walk(SITE):
            if 'index.html' not in files:
                continue
            path = os.path.join(top, 'index.html')
            s = open(path, encoding='utf8').read()
            if 'ows-tokens' not in s:
                continue
            rel = os.path.relpath(path, SITE)
            html = re.search(r'<html\b[^>]*>', s).group(0)
            tiers = re.findall(r'ows-tier-(\w+)', html)
            self.assertEqual(len(tiers), 1, rel)
            self.assertEqual(s.count('<!-- ows-tier: design/tiers/'), 1, rel)
            self.assertLess(s.find('<meta charset="utf-8">'), 1024, rel)
            self.assertEqual(s.count('charset='), 1, rel)
            seen[rel] = tiers[0]
        self.assertEqual(seen['index.html'], 'landing')
        if os.path.join('workspace', 'index.html') in seen:  # a build with --no-workspace has none
            self.assertEqual(seen[os.path.join('workspace', 'index.html')], 'product')
        self.assertEqual(seen[os.path.join('word-study', 'index.html')], 'tool')
        self.assertEqual(seen[os.path.join('sources', 'index.html')], 'project')
        # no page fell through to the default: each built folder is named in the map
        named = set(site_parts.TIER_OF)
        for rel in seen:
            parts = rel.split(os.sep)[:-1]
            if parts and parts[0] in site_parts.CODES:
                parts = parts[1:]
            self.assertIn(parts[0] if parts else '', named, rel)


if __name__ == '__main__':
    unittest.main()
