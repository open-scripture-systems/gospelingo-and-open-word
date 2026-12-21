"""Which pages a release has its layout checked on (scripts/stage_layout.py select_views)."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import site_parts, stage_layout


class SelectViews(unittest.TestCase):
    def test_a_file_in_a_page_folder_checks_that_page_in_english_and_japanese(self):
        views, why = stage_layout.select_views(['tools/index.html'])
        self.assertEqual(views, [('tools/', 'en'), ('tools/', 'ja')])
        self.assertEqual(why[('tools/', 'en')], 'tools/index.html')

    def test_the_longest_folder_wins_and_page_data_counts_as_the_page(self):
        views, _ = stage_layout.select_views(['lab/translation-system/index.html', 'reader/data/jhn.json', 'learn/check/index.html'])
        pages = {p for p, _ in views}
        self.assertEqual(pages, {'lab/translation-system/', 'reader/', 'learn/check/'})

    def test_the_home_page_and_the_reader_are_also_checked_in_each_later_language(self):
        views, _ = stage_layout.select_views(['index.html'])
        later = [c for c in site_parts.CODES if c not in ('en', 'ja')]
        self.assertEqual(views, [('', 'en'), ('', 'ja')] + [('', c) for c in later])

    def test_lists_cards_and_redirect_pages_need_no_layout_check(self):
        views, why = stage_layout.select_views(['sitemap.xml', 'llms.txt', 'README.md', 'og/home.png', 'ja/tools/index.html'])
        self.assertEqual((views, why), ([], {}))

    def test_a_shared_or_unknown_file_checks_every_view(self):
        for f in ('fonts/fonts.css', 'brand/ring.svg', 'something-new/index.html', 'favicon.svg'):
            views, why = stage_layout.select_views(['tools/index.html', f])
            self.assertEqual(views, stage_layout.all_views(), f)
            self.assertEqual(why, {'all': f})

    def test_a_page_folder_outside_the_checked_pages_is_not_a_shared_file(self):
        if not os.path.isfile(os.path.join('site', 'jpnm-review', 'index.html')):
            self.skipTest('needs a built site/')
        self.assertEqual(stage_layout.select_views(['jpnm-review/index.html', 'tools/index.html'])[0], [('tools/', 'en'), ('tools/', 'ja')])

    def test_a_strings_file_checks_the_views_of_its_language(self):
        views, _ = stage_layout.select_views(['i18n/ja.json'])
        self.assertEqual(views, [v for v in stage_layout.all_views() if v[1] == 'ja'])
        later = [c for c in site_parts.CODES if c not in ('en', 'ja')]
        if later:
            c = later[0]
            self.assertEqual(stage_layout.select_views(['i18n/%s.json' % c])[0], [(p, c) for p in stage_layout.MORE_PAGES])
            self.assertEqual(stage_layout.select_views(['workspace/ui-%s.json' % c])[0], [('workspace/', c)])


if __name__ == '__main__':
    unittest.main()
