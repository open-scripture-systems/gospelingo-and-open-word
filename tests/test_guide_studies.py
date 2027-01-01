"""Guided study in the workspace: several studies, a teacher's own study written in the browser, sharing a study
as a file or a link, a hand-in file a teacher opens read only, and a print view. Uses the same page harness as
test_workspace.py (Playwright, built data)."""
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_workspace as tw
from test_workspace import sync_playwright, DATA


JAPANESE = "try { if (localStorage.getItem('ows-lang') === null) localStorage.setItem('ows-lang', 'ja'); } catch (e) {}" + tw.AT_JOHN_1   # these tests read the Japanese page


@unittest.skipUnless(sync_playwright and (DATA / "manifest.json").exists(), "needs Playwright and built data")
class GuideStudies(unittest.TestCase):
    setUpClass = tw.Page.__dict__['setUpClass']      # the same local server and browser, without re-running Page's tests
    tearDownClass = tw.Page.__dict__['tearDownClass']

    def guided(self, width=1440, hash_=""):
        page = self.browser.new_page(viewport={"width": width, "height": 900 if width > 900 else 740})
        page.add_init_script(JAPANESE)
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        page.goto(self.url + hash_)
        page.wait_for_selector(".vs", state="attached")
        if not hash_:
            page.evaluate("document.querySelector('#layoutPick').value = 'guided'; document.querySelector('#layoutPick').dispatchEvent(new Event('change'))")
        page.wait_for_selector(".guide #gpick")
        return page

    def test_four_studies_come_with_the_workspace(self):
        page = self.guided()
        opts = page.eval_on_selector_all("#gpick option", "os => os.map(o => o.textContent)")
        self.assertEqual(opts[:4], ["聖書箇所の基本的な学び", "原語の語句研究", "聖書箇所の釈義", "短いみことばの黙想"])
        page.select_option("#gpick", "wordstudy")
        self.assertIn("語を選ぶ", page.inner_text(".guide h3"))
        self.assertIn("0/8", page.inner_text(".guide"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_teacher_writes_a_study_and_shares_it_by_link(self):
        page = self.guided()
        page.click(".gteach summary")
        page.click('button[data-g="new"]')
        page.fill('input[data-f="title"]', "ヨハネ1章の光")
        page.fill('input[data-f="author"]', "テスト先生")
        page.fill('input[data-f="h"][data-i="0"]', "光ということばを探す")
        page.fill('textarea[data-f="q"][data-i="0"]', "光はどこに何回出てきますか。")
        page.select_option('select[data-f="open"][data-i="0"]', "gsearch")
        page.click('button[data-g="eadd"]')
        page.fill('input[data-f="h"][data-i="1"]', "<b>まとめ</b>")
        page.click('button[data-g="esave"]')
        page.wait_for_selector(".guide #gpick")
        self.assertIn("光ということばを探す", page.inner_text(".guide h3"))
        self.assertIn("テスト先生", page.inner_text(".gdraft"))
        self.assertIn("先生や学生が作った", page.inner_text(".gdraft"))   # not labelled as the site's own draft
        self.assertEqual(page.locator(".guide b:text-is('まとめ')").count(), 0)   # markup is shown as text, never run
        # the link carries the study; a new browser (a student) opening it gets the study and the passage
        page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        page.evaluate("window.workspace.go('Jhn', 3, 1)")
        page.click(".gteach summary")
        page.click('button[data-g="link"]')
        page.wait_for_function("document.querySelector('#gsay').textContent.length > 0")
        link = page.evaluate("navigator.clipboard.readText()")
        self.assertIn("#study=", link)
        self.assertIn("&at=Jhn.3", link)
        page.close()
        student = self.browser.new_context(viewport={"width": 414, "height": 740})
        student.add_init_script(JAPANESE)
        sp = student.new_page()
        errs = []
        sp.on("pageerror", lambda e: errs.append(str(e)))
        sp.goto(self.url + link[link.index("#"):])
        sp.wait_for_selector(".guide #gpick")
        self.assertIn("ヨハネ1章の光", sp.inner_text(".guide"))
        self.assertIn("学びを追加しました", sp.inner_text("#gsay"))
        self.assertIn("3", sp.inner_text(".guide p.small"))           # John 3
        self.assertNotIn("study=", sp.url)                            # the hash is cleared after import
        self.assertEqual(sp.evaluate("document.documentElement.scrollWidth"), 414)
        sp.goto(self.url + link[link.index("#"):])                     # the same link again adds nothing new
        sp.wait_for_selector(".guide #gpick")
        self.assertEqual(sp.eval_on_selector_all("#gpick option", "os => os.filter(o => o.textContent.includes('ヨハネ1章の光')).length"), 1)
        self.assertEqual(errs, [])
        student.close()

    def test_a_broken_link_is_refused_politely(self):
        page = self.guided(hash_="#study=bm90LWpzb24")
        self.assertIn("読める学びではありません", page.inner_text("#gsay"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_hand_in_file_opens_read_only(self):
        page = self.guided()
        page.fill("#gnote", "初めにことばがあった、を何度も読んだ。")
        page.on("dialog", lambda d: d.accept("山田"))
        with page.expect_download() as got:
            page.click('button[data-g="handin"]')
        path = got.value.path()
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.assertEqual(data["kind"], "ows-handin")
        self.assertEqual(data["name"], "山田")
        self.assertEqual(data["notes"]["0"], "初めにことばがあった、を何度も読んだ。")
        # the teacher opens it in their own workspace
        teacher = self.browser.new_context()
        teacher.add_init_script(JAPANESE)
        tp = teacher.new_page()
        tp.goto(self.url)
        tp.wait_for_selector(".vs", state="attached")
        tp.evaluate("document.querySelector('#layoutPick').value = 'guided'; document.querySelector('#layoutPick').dispatchEvent(new Event('change'))")
        tp.wait_for_selector(".guide #gpick")
        tp.click(".gteach summary")
        tp.set_input_files("#gfile", path)
        tp.wait_for_selector(".ghand")
        text = tp.inner_text(".guide")
        self.assertIn("山田", text)
        self.assertIn("初めにことばがあった", text)
        self.assertEqual(tp.locator(".guide textarea").count(), 0)   # read only
        tp.click('button[data-g="hclose"]')
        tp.wait_for_selector("#gnote")
        self.assertEqual(tp.input_value("#gnote"), "")             # the student's answers did not enter the teacher's own
        teacher.close()
        page.close()

    def test_study_file_round_trip_and_print(self):
        page = self.guided()
        page.select_option("#gpick", "exegesis")
        page.click(".gteach summary")
        with page.expect_download() as got:
            page.click('button[data-g="file"]')
        data = json.loads(Path(got.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(data["kind"], "ows-study")
        self.assertEqual(len(data["steps"]), 10)
        page.set_input_files("#gfile", got.value.path())
        page.wait_for_function("document.querySelector('#gsay') && document.querySelector('#gsay').textContent.includes('聖書箇所の釈義')")
        with page.expect_popup() as pop:
            page.evaluate("window.print = () => {}")
            page.click('button[data-g="print"]')
        pw = pop.value
        pw.evaluate("window.print = () => {}")
        pw.wait_for_load_state()
        self.assertIn("書の背景", pw.inner_text("body"))
        self.assertIn("先生や学生が作った", pw.inner_text(".foot"))   # the imported copy is the user's own
        pw.close()
        self.assertEqual(self.errors, [])
        page.close()

    def test_grammar_terms_panel(self):
        page = self.guided()
        tw.rail_open(page, "grammar")
        page.wait_for_selector(".gram .gterm")
        text = page.inner_text(".gram")
        self.assertIn("未完了過去", text)
        self.assertIn("訂正とご意見をいつでも歓迎します", text)
        self.assertIn("「一回だけ」という意味ではありません", text)   # the aorist note against a common mistake
        # John 1 has imperfects (ἦν); an example button selects that word
        imp = page.locator(".gterm:has-text('未完了過去') .gex").first
        imp.click()
        self.assertEqual(page.evaluate("window.workspace.state.strong"), "G1510")
        page.fill("#gmf", "分詞")
        self.assertEqual(page.locator(".gram .gterm").count(), 1)
        self.assertEqual(self.errors, [])
        page.close()

    def test_reading_plan_shared_by_link(self):
        page = self.guided()
        tw.rail_open(page, "readplan")
        page.wait_for_selector(".rplan")
        page.click(".rplan .gteach summary")
        page.click('.rplan button[data-r="new"]')
        page.fill("#rtitle", "12月の通読")
        page.fill("#rlines", "2026-12-01 ヨハネ 1\n2026-12-02 ヨハネ 2-3\nあいうえお 9")
        page.click('.rplan button[data-r="save"]')
        page.wait_for_function("document.querySelector('#rsay').textContent.includes('あいうえお')")   # a line it cannot read is named, nothing saved
        self.assertEqual(page.locator(".rlist").count(), 0)
        page.fill("#rlines", "2026-12-01 ヨハネ 1\n2026-12-02 ヨハネ 2-3\nロマ 8")
        page.click('.rplan button[data-r="save"]')
        page.wait_for_selector(".rlist")
        self.assertEqual(page.locator(".rlist li").count(), 4)          # John 2-3 became two readings
        page.check('.rlist input[data-tick="0"]')
        self.assertIn("1 ／ 4", page.inner_text(".rplan"))
        page.click('.rlist button[data-c="8"]')
        self.assertEqual(page.evaluate("[window.workspace.state.book, window.workspace.state.ch]"), ["Rom", 8])
        page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        page.click(".rplan .gteach summary")
        page.click('.rplan button[data-r="link"]')
        page.wait_for_function("document.querySelector('#rsay').textContent.length > 0")
        link = page.evaluate("navigator.clipboard.readText()")
        page.close()
        student = self.browser.new_context()
        student.add_init_script(JAPANESE)
        sp = student.new_page()
        errs = []
        sp.on("pageerror", lambda e: errs.append(str(e)))
        sp.goto(self.url + link[link.index("#"):])
        sp.wait_for_selector(".rlist")
        self.assertIn("計画を追加しました", sp.inner_text("#rsay"))
        self.assertEqual(sp.locator(".rlist input:checked").count(), 0)   # the teacher's ticks stay with the teacher
        self.assertEqual(errs, [])
        student.close()

    def test_a_ready_plan_shows_the_next_day(self):
        page = self.guided()
        tw.rail_open(page, "readplan")
        page.wait_for_selector("#rready", state="visible")                  # a reader without a plan meets the ready ones, open
        self.assertEqual(page.locator("#rready option").count(), 3)
        page.select_option("#rready", "m-cheyne")
        page.fill("#rfrom", "2027-02-27")
        page.click('.rplan button[data-r="start"]')
        page.wait_for_selector(".rlist")
        day = lambda: page.eval_on_selector_all(".rplan h3 + .rlist .rgo", "ns => ns.map(n => n.dataset.b + n.dataset.c)")
        self.assertEqual(day(), ["Gen1", "Mat1", "Ezr1", "Act1"])
        self.assertEqual(page.locator(".rlist li").count(), 4)              # the other days are not drawn until asked for
        self.assertIn("2027-02-27", page.inner_text(".rlist"))
        for n in range(4):
            page.click('.rlist input[data-tick="%d"]' % n)
        page.wait_for_function("document.querySelector('.rlist').textContent.includes('2027-02-28')")
        self.assertEqual(day(), ["Gen2", "Mat2", "Ezr2", "Act2"])
        self.assertEqual(page.evaluate("document.activeElement.dataset.tick"), "4")   # the keyboard goes on to the next day
        page.click('.rplan [data-every] > summary')
        page.wait_for_function("document.querySelectorAll('.rall li').length > 1500")
        page.locator(".rall .rgo", has_text="1:39-80").first.click()        # a reading can be part of a chapter
        self.assertEqual(page.evaluate("[WS.state.book, WS.state.ch, WS.state.v]"), ["Luk", 1, 39])
        dates = page.evaluate("Object.values(JSON.parse(localStorage['ws.plans']))[0].items.map(x => x.d).filter(Boolean)")
        self.assertEqual((len(dates), dates[2], dates[-1]), (365, "2027-03-01", "2028-02-26"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_ready_plans_cover_the_bible(self):
        """The public plans, checked against the chapters of the Bible: nothing missing, nothing that does not exist."""
        import collections
        import re
        books = tw.load("manifest.json")["books"]
        plans = json.loads((tw.SITE / "plans.json").read_text(encoding="utf-8"))["plans"]
        text = lambda b, c: sorted(map(int, tw.load("t/bsb/%s/%d.json" % (b, c))["v"]))   # the verses of the chapter, as the BSB has them
        whole = {(b, c) for b in books for c in range(1, books[b]["chapters"] + 1)}
        for name, days in plans.items():
            self.assertEqual(len(days), 365, name)
            read = collections.defaultdict(list)
            for ref in " ".join(days).split():
                b, c, v, w = re.fullmatch(r"(\w+)\.(\d+)(?::(\d+))?(?:-(\d+))?", ref).groups()
                if v:
                    read[b, int(c)] += range(int(v), int(w or v) + 1)
                else:
                    for x in range(int(c), int(w or c) + 1):
                        read[b, x] += range(1, max(text(b, x)) + 1)
            self.assertEqual(set(read), whole, name)
            for (b, c), vs in read.items():
                twice = name == "m-cheyne" and (b == "Psa" or not books[b].get("ot"))
                self.assertEqual(sorted(vs), sorted([v for v in range(1, max(text(b, c)) + 1)] * (2 if twice else 1)), (name, b, c))

    def test_reading_aid_and_word_study_mistakes(self):
        page = self.guided()
        cases = page.evaluate("""() => ['λόγος','ἀγάπη','Ἰησοῦς','ἐκκλησία','ὕδωρ','ἄγγελος','πνεῦμα','ψυχή'].map(w => WS.kana(w).ja + '|' + WS.kana(w).en)""")
        self.assertEqual(cases, ["ロゴス|logos", "アガペー|agapē", "イエースース|iēsous", "エックレーシア|ekklēsia", "ヒュドール|hydōr",
                                 "アンゲロス|angelos", "プネウマ|pneuma", "プシュケー|psychē"])
        tw.rail_open(page, "greek")
        page.wait_for_selector(".il .iw")
        page.locator('.iw[data-s="G3056"]').first.click()               # logos in John 1:1
        page.wait_for_selector(".wmenu")
        card = page.inner_text(".wmenu")
        self.assertIn("ロゴス", card)
        self.assertIn("エラスムス式の目安", card)
        page.keyboard.press("Escape")
        tw.rail_open(page, "word")
        page.wait_for_selector(".ws .wfall")
        self.assertIn("ロゴス", page.inner_text(".ws .wsay"))
        self.assertIn("成り立ちから意味を決めること", page.inner_text(".ws .wfall"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_old_testament_chapters(self):
        page = self.guided()
        page.evaluate("window.workspace.go('Gen', 1, 1)")
        page.click('.guide button[data-g="go"][data-i="4"]')               # the original-language step
        self.assertIn("ヘブライ語", page.inner_text(".guide .gact"))
        tw.rail_open(page, "grammar")
        page.wait_for_selector(".gram")
        text = page.inner_text(".gram")
        self.assertIn("新約だけ", text)
        self.assertNotIn("この章にはありません", text)
        tw.rail_open(page, "readplan")
        page.wait_for_selector(".rplan")
        page.click(".rplan .gteach summary")
        page.click('.rplan button[data-r="new"]')
        page.fill("#rtitle", "旧約")
        page.fill("#rlines", "創世記 1-2\n詩篇 23")
        page.click('.rplan button[data-r="save"]')
        page.wait_for_selector(".rlist")
        self.assertEqual(page.locator(".rlist li").count(), 3)
        self.assertEqual(self.errors, [])
        page.close()


if __name__ == "__main__":
    unittest.main()
