"""The interaction kit (design/kit.js, design/components.md "Interaction kit"), in a real browser on the built site:
the home page's ring pause and verse, and the tabs, filter and progress demos on /design/."""
import functools
import http.server
import os
import threading
import unittest
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # the static tests still run
    sync_playwright = None

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
BUILT = (SITE / 'index.html').exists() and (SITE / 'design' / 'index.html').exists()


class Source(unittest.TestCase):
    def test_every_page_carries_the_kit_and_no_label_is_in_it(self):
        kit = (ROOT / 'design' / 'kit.js').read_text(encoding='utf8')
        for word in ('Pause the ring', 'Turn the ring', '輪を'):
            self.assertNotIn(word, kit)  # labels live in the page, where the language layer translates them
        self.assertNotIn('</script', kit)
        self.assertIn('prefers-reduced-motion: reduce', kit)
        if BUILT:
            for folder in ('', 'tools', 'design', 'join'):
                page = (SITE / folder / 'index.html').read_text(encoding='utf8')
                self.assertIn('OWS.lang = function', page, folder or 'home')

    def test_loops_pause_in_motion_css(self):
        css = (ROOT / 'design' / 'motion.css').read_text(encoding='utf8')
        self.assertIn('[data-ows-loop].is-paused', css)
        self.assertIn('[data-ows-loop].is-away', css)


@unittest.skipUnless(sync_playwright and BUILT, 'needs Playwright and the built site')
class InTheBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        cls.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(SITE)))
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = 'http://127.0.0.1:%d/' % cls.httpd.server_address[1]
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch(args=['--mute-audio'])
        except Exception:
            shells = sorted((Path.home() / 'Library' / 'Caches' / 'ms-playwright').glob('chromium_headless_shell-*/*/chrome-headless-shell'))
            if not shells:
                cls.pw.stop(); cls.httpd.shutdown()
                raise unittest.SkipTest('no Chromium found')
            cls.browser = cls.pw.chromium.launch(executable_path=str(shells[-1]), args=['--mute-audio'])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); cls.httpd.shutdown()

    def open(self, path, **ctx):
        page = self.browser.new_page(viewport={'width': 1280, 'height': 900}, **ctx)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(self.base + path, wait_until='load')
        page.wait_for_function('window.OWS && OWS.lang')
        return page, errors

    def test_home_ring_pause_and_verse(self):
        page, errors = self.open('')
        btn = page.locator('.ows-orbit-pause')
        self.assertTrue(btn.is_visible())
        self.assertEqual(btn.inner_text().strip(), 'Pause the ring')
        btn.click()
        self.assertEqual(btn.get_attribute('aria-pressed'), 'true')
        self.assertIn('is-paused', page.locator('#ows-orbit').get_attribute('class'))
        self.assertEqual(btn.inner_text().strip(), 'Turn the ring')
        logos = page.locator('.ows-il-w[data-ows-key="G3056"]')
        logos.first.click()
        self.assertEqual(logos.first.get_attribute('aria-pressed'), 'true')
        self.assertIn('is-same', logos.nth(1).get_attribute('class'))
        self.assertIn('This word stands', page.locator('.ows-il-out').inner_text())
        self.assertEqual(errors, [])
        page.close()

    def test_home_in_japanese_labels_and_verse(self):
        page, errors = self.open('?lang=ja')
        page.wait_for_timeout(500)
        self.assertEqual(page.locator('.ows-orbit-pause').inner_text().strip(), '輪を止める')
        page.locator('.ows-il-w[data-ows-key="G3056"]').first.click()
        self.assertIn('この語は', page.locator('.ows-il-out').inner_text())
        self.assertEqual(errors, [])
        page.close()

    def test_less_motion_hides_the_pause_and_fills_progress(self):
        page, errors = self.open('', reduced_motion='reduce')
        self.assertFalse(page.locator('.ows-orbit-pause').is_visible())
        page.close()
        page, errors = self.open('design/', reduced_motion='reduce')
        self.assertEqual(page.locator('[data-ows-progress]').evaluate("e => e.style.getPropertyValue('--ows-progress')"), '1')
        page.close()

    def test_tabs_filter_and_progress_on_the_design_page(self):
        page, errors = self.open('design/')
        panels = page.locator('#g-panel-a, #g-panel-b, #g-panel-c')
        self.assertEqual([p.is_visible() for p in panels.all()], [True, False, False])
        page.locator('#g-tab-a').focus()
        page.keyboard.press('ArrowRight')
        self.assertEqual(page.locator('#g-tab-b').get_attribute('aria-selected'), 'true')
        self.assertTrue(page.locator('#g-panel-b').is_visible())
        page.keyboard.press('End')
        self.assertTrue(page.locator('#g-panel-c').is_visible())
        box = page.locator('[data-ows-filter="#g-books"]')
        box.fill('ma')
        self.assertEqual(page.locator('#g-books > li:visible').count(), 2)  # Matthew, Mark
        self.assertEqual(page.locator('label:has([data-ows-filter="#g-books"]) [data-ows-count]').inner_text(), '2')
        bar = page.locator('[data-ows-progress]')
        bar.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        self.assertNotEqual(bar.evaluate("e => e.style.getPropertyValue('--ows-progress')"), '')
        self.assertEqual(errors, [])
        page.close()

    def test_peek_filter_text_and_rise_for_added_parts(self):
        page, errors = self.open('design/')
        page.locator('[data-ows-filter="#g-names"]').fill('pet')
        self.assertEqual(page.locator('#g-names > li:visible').count(), 1)
        link = page.locator('[data-ows-peek] a[href="../reader/#Jhn.1.1"]')
        link.scroll_into_view_if_needed()
        link.hover()
        page.wait_for_selector('.ows-peek:not([hidden]) .ows-il-w', timeout=10000)
        self.assertIn('Word', page.locator('.ows-peek').inner_text())
        page.keyboard.press('Escape')
        page.wait_for_selector('.ows-peek[hidden]', state='attached')
        added = page.evaluate("""() => new Promise(done => {
            const el = document.createElement('div'); el.setAttribute('data-ows-rise', ''); el.textContent = 'later';
            el.style.marginTop = '3000px'; document.body.appendChild(el);
            setTimeout(() => { el.scrollIntoView(); setTimeout(() => done(el.className), 300); }, 100);
        })""")
        self.assertIn('ows-rise-in', added)
        self.assertEqual(errors, [])
        page.close()

    def test_design_page_opens_a_tab_from_the_address(self):
        page, errors = self.open('design/#g-panel-c')
        self.assertTrue(page.locator('#g-panel-c').is_visible())
        self.assertFalse(page.locator('#g-panel-a').is_visible())
        page.close()


if __name__ == '__main__':
    unittest.main()
