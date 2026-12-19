"""Every scene of the Screen Guide shows its description and note in Spanish, Chinese and French as well as English and
Japanese (2026-12-15). The translations live in bench/screen/i18n/<code>.json, apart from the hub copy, so a --sync of
the hub data keeps them; a scene added to the hub without a translation fails here until one is added."""
import json, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import export_screen_guide as G  # noqa: E402


class ScreenGuideLanguages(unittest.TestCase):
    def test_every_scene_text_has_its_three_translations(self):
        with tempfile.TemporaryDirectory() as tmp:
            idx = G.build(tmp)
            missing = []
            for w in idx['works']:
                for s in w['seasons']:
                    with open(os.path.join(tmp, '%s-s%d.json' % (w['id'], s['season'])), encoding='utf8') as f:
                        data = json.load(f)
                    for e in data['episodes']:
                        for sc in e['scenes']:
                            for k in ('description', 'note'):
                                if sc.get(k):
                                    missing += ['%s %s_%s' % (sc['id'], k, c) for c in G.I18N_CODES if not sc.get('%s_%s' % (k, c))]
        self.assertFalse(missing, missing[:10])

    def test_no_dash_and_no_bsb_label_on_a_translated_quote(self):
        for c in G.I18N_CODES:
            with open(os.path.join(G.I18N, c + '.json'), encoding='utf8') as f:
                text = f.read()
            self.assertNotIn('—', text, c)
            self.assertNotIn('–', text, c)
            self.assertNotIn('BSB', text, c)  # the quotes are rendered in the language, not the BSB's words


if __name__ == '__main__':
    unittest.main()
