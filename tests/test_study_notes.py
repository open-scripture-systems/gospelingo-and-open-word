"""The study notes (scripts/export_study_notes.py): what is kept of a note, and that nothing unsafe or unreviewed comes through."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import export_study_notes as sn  # noqa: E402

BOOKS = {'43': 'Jhn', '62': '1Jn'}
REF = '<data class="bible-ref" data-start-ref="62004009" data-end-ref="62004010">1&nbsp;John 4:9</data>'
THEME = ' (see “<data class="resource-ref" data-content-id="1" data-resource-code="AquiferOpenStudyNotesThemes" data-language="eng">Blessing</data>” Theme Note)'


def note(ref, content, review='Professional', language='eng'):
    return {'title': 't', 'index_reference': ref, 'review_level': review, 'language': language, 'content': content}


class StudyNotes(unittest.TestCase):
    def test_a_note_becomes_simple_safe_html(self):
        self.assertEqual(sn.clean('<p>God loves (%s).</p><h3></h3>' % REF, BOOKS),
                         '<p>God loves <span class="nb">(<button class="lx-ref" data-ref="1Jn.4.9">1 John 4:9</button>).</span></p>')
        self.assertEqual(sn.clean('<ul><li><p><em>a</em> &lt;b&gt; <span onclick="x()">c</span></p></li></ul>', BOOKS), '<ul><li><p><em>a</em> &lt;b&gt; c</p></li></ul>')
        self.assertEqual(sn.clean('<p>a<img src=x onerror=alert(1)><a href="javascript:x">b</a></p>', BOOKS), '<p>ab</p>')

    def test_a_pointer_to_an_article_that_is_not_here_goes_and_the_words_stay(self):
        self.assertEqual(sn.clean('<p>He blessed them%s. Then</p>' % THEME, BOOKS), '<p>He blessed them. Then</p>')
        other = THEME.replace('Themes', '')
        self.assertIn('Blessing', sn.clean('<p>x%s</p>' % other.replace(' Theme Note', ''), BOOKS))
        for said, kept in (
                ('<ul><li><p><em>again:</em> He came. See the “Lot” Profile.</p></li><li><p><em>baptized</em>: See “Baptism” Theme Note.</p></li></ul>',
                 '<ul><li><p><em>again:</em> He came.</p></li></ul>'),
                ('<p>be baptized: See “Baptism” Theme Note.</p>', ''),
                ('<p>He ran (see 1&nbsp;John Book Introduction, “Setting”). Then</p>', '<p>He ran. Then</p>'),
                ('<p>He ran (see Mark 1:2; see also “Joy” Theme Note).</p>', '<p>He ran (see Mark 1:2).</p>'),
                ('<p>He ran (see “Joy” Theme Note; see also Mark 1:2).</p>', '<p>He ran (see Mark 1:2).</p>')):
            self.assertEqual(sn.clean(said, BOOKS), kept)

    def test_only_reviewed_english_and_the_whole_passage_first(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, '43.content.json').write_text(json.dumps([
                note('43003016', '<p>verse</p>'), note('43003016-43003021', '<p>passage</p>'), note('43003035-43004002', '<p>over</p>'),
                note('43003017', '<p>no</p>', review='None'), note('43003018', '<p>non</p>', language='fra'), note('43003019', '<p> </p>')]), encoding='utf8')
            got = sn.notes(Path(d), BOOKS)
        self.assertEqual(got, {('Jhn', 3): [[16, '<p>passage</p>', '3:16-21', 21], [16, '<p>verse</p>', '3:16', 16], [35, '<p>over</p>', '3:35-4:2', 999]]})

    @unittest.skipUnless((sn.DATA / 'c' / sn.ID).exists(), 'no study notes built here')
    def test_the_built_notes(self):
        n, tags = 0, set()
        for f in (sn.DATA / 'c' / sn.ID).glob('*/*.json'):
            for v, body, label, to in json.loads(f.read_text(encoding='utf8'))['notes']:
                n += 1
                tags |= set(re.findall(r'<([a-z0-9]+)', body))
                self.assertEqual(re.sub(r'<button class="lx-ref" data-ref="[1-3A-Za-z]{3}\.\d+\.\d+">|<span class="nb">|</?(?:p|ul|ol|li|em|strong|button|span)>', '', body).count('<'), 0, (f, label))
                self.assertLessEqual(v, to)
                self.assertNotRegex(re.sub('<[^>]*>', '', body), r'Theme Note|Book Introduction|(?:”|&quot;) Profile', (f, label))
        self.assertGreater(n, 16000)
        self.assertEqual(tags, {'p', 'ul', 'ol', 'li', 'em', 'strong', 'button', 'span'})
        self.assertIn('CC BY-SA 4.0', (sn.DATA / 'c' / sn.ID / 'LICENCE.txt').read_text(encoding='utf8'))

    @unittest.skipUnless(list(sn.RAW.glob('*.content.json')), 'no source files here')
    def test_the_notes_left_out_are_the_ones_named(self):
        ids = {}
        for f in sn.RAW.glob('*.content.json'):
            ids.update({n['content_id']: n['title'] for n in json.loads(f.read_text(encoding='utf8')) if n['content_id'] in sn.LEFT_OUT})
        self.assertEqual({k: v.replace('\u2013', '-') for k, v in ids.items()}, sn.LEFT_OUT)

    def test_the_sources_page_has_the_row_only_with_the_notes(self):
        import site_parts
        s = Path(ROOT, 'frontends', 'home', 'sources.html').read_text(encoding='utf8')
        without, with_ = site_parts.held(s, []), site_parts.held(s, ['study-notes'])
        self.assertNotIn('Aquifer', without)
        for part in ('Mission Mutual', 'Tyndale House Publishers', 'creativecommons.org/licenses/by-sa/4.0/', 'BibleAquifer/AquiferOpenStudyNotes', 'Changed here'):
            self.assertIn(part, with_)
        for page in (without, with_):
            self.assertNotIn('held', page)
            self.assertEqual(page.count('<li>'), page.count('</li>'))

    def test_the_public_site_leaves_the_notes_out_until_a_build_names_them(self):
        import site_parts
        self.assertNotIn(site_parts.HELD_NOTES, site_parts.WITH)
        make = Path(ROOT, 'Makefile').read_text(encoding='utf8') + Path(ROOT, 'scripts', 'ship_site.py').read_text(encoding='utf8')
        self.assertNotIn('study-notes', make)   # the switch is Kentaro's: he judges the teaching first


if __name__ == '__main__':
    unittest.main()
