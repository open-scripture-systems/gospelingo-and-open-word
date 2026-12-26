"""The Bible read aloud in Open Word (frontends/workspace/listen.js, frontends/learn/voice.js). A browser driven by a test never speaks:
voice.js writes down what it would say, with the function that is called when the verse has been said."""
import os
import unittest
from pathlib import Path

from tests import test_workspace as tw

ROOT = Path(__file__).resolve().parent.parent
SAID = "(window.__spoken || []).map(x => x.text)"


class Voice(unittest.TestCase):
    def test_the_lessons_and_the_bible_share_one_voice(self):
        a, b = ROOT / "frontends" / "learn" / "voice.js", ROOT / "frontends" / "workspace" / "voice.js"
        self.assertTrue(b.is_symlink())
        self.assertEqual(a.read_text(encoding="utf8"), b.read_text(encoding="utf8"))
        self.assertIn("var voice = window.owsVoice;", (ROOT / "frontends" / "learn" / "common.js").read_text(encoding="utf8"))


class Held(unittest.TestCase):
    def test_the_site_has_all_of_listen_or_none_of_it(self):
        """Held until a person has heard it on a real phone: only a build with OWS_WITH=listen has it."""
        out = tw.ROOT / "site" / "workspace"
        if not (out / "index.html").exists():
            self.skipTest("no built site")
        page = (out / "index.html").read_text(encoding="utf8")
        for f in ("voice.js", "listen.js"):
            self.assertEqual('src="%s' % f in page, (out / f).exists(), f)
        self.assertEqual((out / "voice.js").exists(), (out / "listen.js").exists())
        held = "listen" not in os.environ.get("OWS_WITH", "").split(",")
        if held:
            self.assertFalse((out / "listen.js").exists())


@unittest.skipUnless((tw.DATA / "manifest.json").exists(), "no workspace data")
class Page(tw.Page):
    def end(self, page):
        page.evaluate("window.__spoken[window.__spoken.length - 1].done()")

    def test_reads_verse_by_verse_follows_the_reader_and_stops(self):
        for width in (375, 1280):
            page = self.open(width, wait=".vs", layout=None, lang="en")
            page.evaluate("WS.go('Jhn', 3, 16)")
            page.wait_for_function("WS.state.v === 16")
            page.click('[data-listen="bsb"]')
            self.assertTrue(page.evaluate(SAID)[-1].startswith("For God so loved the world"))
            self.assertIn("3:16", page.inner_text("#listen"))
            page.wait_for_function('''(() => { const n = document.querySelector('.vs[data-text="bsb"][data-verse="16"]'), a = n.getBoundingClientRect(),
                r = n.closest('.pane').getBoundingClientRect(); return a.top >= r.top && a.top < r.bottom; })()''')   # and the verse is in view
            self.end(page)
            self.assertEqual(page.evaluate("WS.state.v"), 17)                      # the page follows the voice
            page.click('.vs[data-text="bsb"][data-verse="19"] .vn')                # a tap goes on from there
            self.assertTrue(page.evaluate(SAID)[-1].startswith("And this is the verdict"))
            page.click('#listen [data-l="play"]')                                  # pause: the end of a verse that was stopped starts nothing
            n = page.evaluate("window.__spoken.length")
            self.end(page)
            self.assertEqual(page.evaluate("window.__spoken.length"), n)
            page.click('#listen [data-l="next"]')
            self.assertEqual(page.evaluate("[WS.state.v, window.__spoken.length]"), [20, n])
            page.click('#listen [data-l="play"]')
            self.assertEqual(page.evaluate("window.__spoken.length"), n + 1)
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            page.click('#listen [data-l="stop"]')
            self.assertFalse(page.is_visible("#listen"))
            self.assertTrue(page.evaluate("document.activeElement.matches('[data-listen]')"))
            self.assertEqual(self.errors, [])
            page.close()

    def test_goes_on_to_the_next_chapter_and_ends_with_the_book(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        page.evaluate("WS.go('Php', 3, 21)")
        page.wait_for_selector('.vs[data-text="bsb"][data-verse="21"]')
        page.click('[data-listen="bsb"]')
        self.end(page)
        page.wait_for_function("WS.state.ch === 4 && WS.state.v === 1 && window.__spoken.length === 2")
        page.evaluate("WS.selectVerse(WS.lastVerse())")
        page.wait_for_function("window.__spoken.length === 3")
        self.end(page)
        self.assertFalse(page.is_visible("#listen"))
        self.assertEqual(self.errors, [])

    def listening(self, ref, width=1280):
        page = self.open(width, wait=".vs", layout=None, lang="en")
        page.evaluate("r => WS.go(r[0], r[1], r[2])", ref)
        page.wait_for_function("v => WS.state.v === v", arg=ref[2])
        page.wait_for_selector('.vs[data-text="bsb"][data-verse="%d"]' % ref[2])
        page.click('[data-listen="bsb"]')
        page.wait_for_selector("#listen button")
        return page

    def test_the_voice_stops_with_the_bible_it_reads(self):
        for what in ("WS.dock.getPanel('bsb').api.close()", "WS.swapText('bsb', 'web')"):
            page = self.listening(["Jhn", 3, 16])
            page.evaluate(what)
            page.wait_for_selector("#listen", state="hidden")
            self.assertEqual(self.errors, [], what)
            page.close()
        page = self.listening(["Jhn", 3, 16])                  # another layout puts the same Bible up again: it goes on
        page.select_option("#layoutPick", "passage")
        page.wait_for_timeout(400)
        self.assertTrue(page.is_visible("#listen"))
        page.close()

    def test_a_number_without_a_verse_is_passed_in_the_way_the_reader_goes(self):
        page = self.listening(["Jhn", 5, 5])                    # the BSB has no John 5:4
        page.click('#listen [data-l="back"]')
        self.assertIn("5:3", page.inner_text("#listen"))
        page.click('#listen [data-l="play"]')
        page.click('#listen [data-l="next"]')                   # and the same while it is paused
        self.assertIn("5:5", page.inner_text("#listen"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_a_voice_that_fails_says_so(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        page.add_init_script("""Object.defineProperty(navigator, 'webdriver', { get: () => false });
            Object.defineProperty(window, 'speechSynthesis', { value: { getVoices: () => [{ lang: 'en-US', localService: true }], cancel: () => {},
                speak: u => setTimeout(() => u.onerror({ error: 'synthesis-failed' }), 50) } });
            window.SpeechSynthesisUtterance = function (t) { this.text = t; };""")
        page.reload()
        page.wait_for_selector('[data-listen="bsb"]')
        page.click('[data-listen="bsb"]')
        page.wait_for_function("document.body.innerText.includes('Press Listen to try again')")
        self.assertFalse(page.is_visible("#listen"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_furigana_is_what_is_said_and_each_bible_has_its_own_voice(self):
        page = self.open(1280, wait=".vs", layout="nichiei", lang="ja")
        page.evaluate("WS.ensurePanel('kougo').api.setActive()")
        page.wait_for_selector('.vs[data-text="kougo"]')
        page.click('[data-listen="kougo"]')
        said = page.evaluate("window.__spoken[window.__spoken.length - 1]")
        self.assertEqual(said["lang"], "ja-JP")
        self.assertNotRegex(said["text"], "[\u4e00-\u9fff]")
        self.assertEqual(page.locator('[data-listen="sblgnt"], [data-listen="grc"]').count(), 0)


for _name in [n for n in dir(tw.Page) if n.startswith("test_")]:
    setattr(Page, _name, None)

if __name__ == "__main__":
    unittest.main()
