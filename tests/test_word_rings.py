"""Word Study rings: an English diagram and a Japanese diagram, in the Study Workspace tile and on the Word Study page.

The Japanese ring is the Kougo-yaku draft alignment (machine work, unverified). These tests read the sources and the
built workspace data; the last ones run the Word Study page's loader in Node with a stand-in for fetch, and are skipped
when Node is missing. The browser flow is in tests/test_workspace.py (test_slice_end_to_end).
"""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WS = ROOT / "frontends" / "workspace"
DATA = WS / "data"
TEMPLATE = (ROOT / "frontends" / "study" / "template.html").read_text(encoding="utf-8")
WORDSTUDY = (WS / "wordstudy.js").read_text(encoding="utf-8")
CSS = (WS / "app.css").read_text(encoding="utf-8")
JA = json.loads((ROOT / "frontends" / "i18n" / "ja.json").read_text(encoding="utf-8"))


def load(rel):
    return json.loads((DATA / rel).read_text(encoding="utf-8"))


def draft_built():
    return (DATA / "ws-align").is_dir() and (DATA / "manifest.json").exists() and load("manifest.json")["alignment"]["present"]


needs_draft = unittest.skipUnless(draft_built(), "built without --draft-alignment: no draft to test")
RING = TEMPLATE.split("// JAPANESE-RING-START", 1)[1].split("// JAPANESE-RING-END", 1)[0]


class WorkspaceDiagrams(unittest.TestCase):
    def test_two_named_diagrams(self):
        self.assertIn("ringEn: { en: 'English', ja: '英語' }", WORDSTUDY)
        self.assertIn("ringJa: { en: 'Japanese', ja: '日本語' }", WORDSTUDY)
        self.assertIn("diagramHTML('en', cm, ix, names) + diagramHTML('ja', cm, ix, names)", WORDSTUDY)
        self.assertIn("drawRings('en', ix, names, cm);", WORDSTUDY)
        self.assertIn("drawRings('ja', ix, names, cm);", WORDSTUDY)
        # each diagram is its own svg, with its own centre label, and its legend comes right after it
        self.assertRegex(WORDSTUDY, r"<svg class=\"rings\" data-ring=\"' \+ kind \+ '\"[^\n]+\n\s+legendHTML\(kind, cm\[kind\]")
        self.assertIn("t(kind === 'ja' ? 'ringJa' : 'ringEn') + ' · ' + N + '×'", WORDSTUDY)

    def test_japanese_diagram_is_labelled_a_draft_in_words(self):
        body = WORDSTUDY.split("function diagramHTML", 1)[1].split("function ledgerHTML", 1)[0]
        self.assertEqual(body.count("JA + ' · ' + esc(t('draftTag'))"), 2)   # with a ring, and with no rendering to show
        self.assertIn("ringcol' + (ja ? ' draft' : '')", body)
        self.assertIn("draftTag: { en: 'DRAFT', ja: '下書き' }", WORDSTUDY)

    def test_flag_off_shows_the_hidden_text_and_the_switch(self):
        body = WORDSTUDY.split("function diagramHTML", 1)[1].split("function ledgerHTML", 1)[0]
        off = body.split("names.indexOf(JA) < 0", 1)[1].split("}", 1)[0]
        self.assertIn("t('rendOff')", off)
        self.assertIn('data-flag-on="1"', off)
        # a build without the draft has no Japanese diagram at all, and neither has a page whose own Bible has the links
        self.assertIn("if (ja && !(WS.manifest.alignment.present && WS.manifest.rings.draft && WS.LT() === WS.ja())) return '';", body)

    def test_selection_and_keyboard_still_work(self):
        self.assertIn("ev.target.closest('[data-label]')", WORDSTUDY)
        self.assertIn("path.slice[data-label]", WORDSTUDY)
        self.assertIn("ev.key === 'Enter' || ev.key === ' '", WORDSTUDY)
        self.assertIn("'aria-label': v + ': ' + name + ', ' + s.n + ' / ' + N", WORDSTUDY)
        self.assertIn('aria-pressed="\' + isSel(kind, l)', WORDSTUDY)
        self.assertIn("svg.classList.toggle('dim', !!sel && sel.kind === kind)", WORDSTUDY)

    def test_layout_follows_the_tile_not_the_window(self):
        rule = re.search(r"\.ringpair \{([^}]*)\}", CSS).group(1)
        self.assertIn("flex-wrap: wrap", rule)
        self.assertRegex(CSS, r"\.ringcol \{ flex: 1 1 \d+px; min-width: 0;")
        self.assertIn(".ringcol.draft, .ringcol.off { background: var(--warn-bg); border: 1px dashed var(--warn-line); }", CSS)
        block = CSS.split("/* Word Study: the English diagram", 1)[1].split(".wlg {", 1)[0]
        self.assertNotIn("@media", block)
        self.assertNotRegex(block, r"#[0-9a-fA-F]{3,8}\b")               # tokens only

    def test_kougo_section_is_kept(self):
        self.assertIn("' hidden') + '><h3>' + esc(t('rend'))", WORDSTUDY)


class StudyPageJapaneseRing(unittest.TestCase):
    def test_section_starts_hidden_and_says_draft_in_words(self):
        sec = re.search(r'<section class="box jabox" id="ja"[^>]*>.*?</section>', TEMPLATE, re.S).group(0)
        self.assertIn(' hidden>', sec.split('>', 1)[0] + '>')
        # no made-by-AI or not-checked label (Kentaro, 2026-12-10)
        self.assertNotIn('DRAFT', sec)
        self.assertNotIn("no person has checked", sec)
        self.assertIn('href="../workspace/"', sec)
        self.assertIn('id="h-eng">How it is translated in English<', TEMPLATE)
        self.assertIn('id="h-ja">How it is translated in Japanese<', TEMPLATE)

    def test_strings_have_japanese(self):
        sec = re.search(r'<section class="box jabox" id="ja".*?</section>', TEMPLATE, re.S).group(0)
        static = [re.sub(r"\s+", " ", x).strip() for x in re.findall(r">([^<>]*[A-Za-z][^<>]*)<", sec)]
        static += re.findall(r'aria-label="([^"]+)"', sec)
        static += ["How it is translated in English", "shown unlinked", "No Japanese rendering is shown for this word.",
                   "Tap a slice to list the verses where the Kougo-yaku renders this word that way."]
        for s in static:
            self.assertIn(s, JA["text"], s)
        self.assertNotIn("· DRAFT, unverified", JA["text"])
        for s in ("No Japanese rendering is shown for this word.", "Tap a slice to list the verses where the Kougo-yaku renders this word that way."):
            self.assertIn("'%s'" % s, RING)
        text = json.dumps(JA, ensure_ascii=False) + TEMPLATE + WORDSTUDY + CSS
        self.assertNotIn(chr(0x2014), text)
        self.assertNotIn(chr(0x2013), text)

    def test_only_the_published_kougo_draft_is_read(self):
        self.assertIn("const JA_NAME = '口語訳', JA_BASE = '../workspace/data/';", RING)
        self.assertEqual(set(re.findall(r"jaFile\('([^']+)'", RING)), {"ws-align", "ws"})
        self.assertNotIn("lex.align", RING)                              # 1.7 MB: never fetched by this page
        for banned in ("新改訳", "STEPANO", "api.bible", "API.Bible"):
            self.assertNotIn(banned, TEMPLATE)
        self.assertIn("if (HE || DATA.lemmas || !k.startsWith('G') || document.documentElement.lang !== 'ja') return;", RING)   # Hebrew page, single-file build, pages in another language

    def test_slices_are_buttons_with_names(self):
        self.assertIn("'aria-label': `${JA_NAME}: ${s.name}, ${s.n} of ${N}`", RING)
        self.assertIn("p.setAttribute('aria-pressed', String(s.i === jaSel))", RING)
        self.assertEqual(RING.count("e.key === 'Enter' || e.key === ' '"), 2)   # slice and legend row

    @needs_draft
    def test_data_lines_up(self):
        lex = json.loads((ROOT / "frontends" / "lexicon.json").read_text(encoding="utf-8"))
        m = load("manifest.json")
        self.assertEqual(m["texts"]["grc"]["books"], lex["books"])       # the page turns [book, ch, verse] into its own refs
        words = load("lex.json")
        e = words["G0746"]
        self.assertEqual(e["w"], "G07")                                  # the file of the first three characters
        a, w = load("ws-align/G07.json")["words"]["G0746"], load("ws/G07.json")["G0746"]
        self.assertEqual(len(a["x"]), len(w["o"]))
        self.assertEqual(sum(1 for i in a["x"] if i >= 0 and a["t"][i] == "初め"), 29)
        for k, e in words.items():                                       # every word is in its 3-character file or its own
            self.assertIn(e["w"], (k[:3], k), k)
        self.assertEqual(words["G2532"]["w"], "G2532")
        self.assertLess(max(f.stat().st_size for f in (DATA / "ws-align").iterdir()), 100_000)


NODE = shutil.which("node")
HARNESS = r"""
const files = JSON.parse(process.argv[process.argv.length - 1]), asked = [];
globalThis.fetch = u => { asked.push(u); return Promise.resolve(u in files ? { ok: true, json: () => Promise.resolve(files[u]) } : { ok: false, status: 404 }); };
const box = { hidden: true }, HE = false, DATA = {}, cur = 'G0746';
const $ = id => box, document = { documentElement: { lang: '@LANG@' } };
let drawn = 0;
%s
drawJa = () => { drawn++; };
(async () => {
  await showJa('G0746'); const first = { hidden: box.hidden, drawn, word: jaWord && { t: jaWord.t, x: jaWord.x, refs: jaWord.refs } };
  console.log(JSON.stringify({ first, asked }));
})();
"""


@unittest.skipUnless(NODE, "Node is not installed")
class StudyPageLoader(unittest.TestCase):
    def run_page(self, files, lang='ja'):
        code = HARNESS.replace('@LANG@', lang) % RING.replace("function drawJa()", "function drawJa0()").replace("const JA_FILES", "var drawJa; const JA_FILES")
        out = subprocess.run([NODE, "-e", code, "--", json.dumps(files)], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_hidden_when_the_site_has_no_draft(self):
        r = self.run_page({})                                            # --no-workspace, or OWS_DRAFT=0
        self.assertTrue(r["first"]["hidden"])
        self.assertEqual(r["first"]["drawn"], 0)
        self.assertEqual(r["asked"], ["../workspace/data/ws-align/G07.json", "../workspace/data/ws-align/G0746.json"])

    def test_hidden_when_the_word_is_not_in_the_draft(self):
        r = self.run_page({"../workspace/data/ws-align/G07.json": {"words": {"G0700": {"t": ["x"], "x": [0]}}}})
        self.assertTrue(r["first"]["hidden"])

    def test_shown_with_refs_when_the_draft_is_there(self):
        files = {"../workspace/data/ws-align/G07.json": {"words": {"G0746": {"t": ["初め", "支配"], "x": [0, 1, -2]}}},
                 "../workspace/data/ws/G07.json": {"G0746": {"o": [[0, 19, 4, 12], [2, 20, 20, 3], [3, 1, 1, 2]]}}}
        r = self.run_page(files)
        self.assertFalse(r["first"]["hidden"])
        self.assertEqual(r["first"]["drawn"], 1)
        self.assertEqual(r["first"]["word"]["refs"], [19004, 2020020, 3001001])
        r = self.run_page(files, 'en')                                   # the English page has no Japanese ring and asks for no file
        self.assertTrue(r["first"]["hidden"])
        self.assertEqual(r["asked"], [])

    def test_hidden_when_the_two_files_disagree(self):
        files = {"../workspace/data/ws-align/G07.json": {"words": {"G0746": {"t": ["初め"], "x": [0, 0]}}},
                 "../workspace/data/ws/G07.json": {"G0746": {"o": [[0, 19, 4, 12]]}}}
        self.assertTrue(self.run_page(files)["first"]["hidden"])


if __name__ == "__main__":
    unittest.main()
