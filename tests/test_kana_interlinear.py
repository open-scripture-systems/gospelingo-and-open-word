"""Katakana readings in the Greek interlinear (Japanese screens): kana.js gives the reading, panels.js shows it."""
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.join(ROOT, 'frontends', 'workspace')


@unittest.skipUnless(shutil.which('node'), 'node not installed')
class KanaReading(unittest.TestCase):
    def reading(self, words):
        js = "var WS={};" + open(os.path.join(WS, 'kana.js'), encoding='utf8').read() + \
             ";console.log(JSON.stringify(%s.map(function(w){return WS.kana(w);})))" % json.dumps(words, ensure_ascii=False)
        return json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)

    def test_common_words(self):
        got = self.reading(['λόγος', 'θεός', 'ἀγάπη', 'Ἰησοῦς'])
        self.assertEqual(got[0], {'ja': 'ロゴス', 'en': 'logos'})
        self.assertEqual(got[1]['ja'], 'テオス')
        self.assertTrue(got[2]['ja'].endswith('ー'), got[2])   # η is shown long
        self.assertIn('ー', got[3]['ja'])                       # ου as ウー

    def test_interlinear_shows_it_on_japanese_screens_only(self):
        src = open(os.path.join(WS, 'panels.js'), encoding='utf8').read()
        # was "state.lang !== 'en'": Spanish, Chinese and French screens are not Japanese screens either (WS.enLike(), app.js)
        self.assertIn("!WS.enLike() && !!WS.kana", src)
        self.assertIn('data-kana', src)
        self.assertIn('エラスムス式', src)   # the page says which reading it follows
