#!/usr/bin/env python3
"""The site is English first (Kentaro, 2026-12-25): a new visitor reads English, also with a browser set to Japanese, and no
Japanese is mixed into the English pages. Japanese stays where it is the subject, and as one language of the globe menu.

Every page of the built site is opened in a browser set to Japanese, and every kana or kanji a reader can see, a screen reader
can say or a search engine can read is listed. What may stay is named in ALLOWED, with the reason.
"""
import functools
import http.server
import os
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
sys.path.insert(0, str(ROOT / "scripts"))

try:
    import quiet_browser
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

# Pages whose subject is Japanese: a dialect, a Japanese course, a review of Japanese words, type samples of the design system
SUBJECT = {"languages/nagoya", "languages/mikawa", "gospel-japanese", "jpnm-review", "learn/check", "review-send", "lessons", "design"}
ALLOWED = {
    ".": {"言語", "语言"},                    # the wall of the word "language" in many languages
    "lab": {"言語", "语言"},
    "learn": {"日本語", "中文"},              # the languages to learn, each by its own name
    "sources": {"Open Chinese Contemporary Bible (当代译本), simplified and traditional", "Chinese Union Version of 1919 (和合本)",
                "Chinese Union Version (simplified script), 新标点和合本"},   # Chinese Bibles by their own names
}
SEEN = r"""() => {
  const J = /[぀-ヿ一-鿿]/, out = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) {
    const e = w.currentNode.parentElement;
    if (e && e.closest('#word [lang="ja"], #word [lang^="zh"]')) continue;  // words/: the Bibles of the concordance, each marked with its language
    if (J.test(w.currentNode.data) && e && !/^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(e.tagName) && e.checkVisibility({ visibilityProperty: true })) out.push(w.currentNode.data.trim());
  }
  document.querySelectorAll('[aria-label], [alt], [title], [placeholder]').forEach(e => ['aria-label', 'alt', 'title', 'placeholder'].forEach(a => {
    const v = e.getAttribute(a); if (v && J.test(v) && e.checkVisibility()) out.push(v); }));
  document.querySelectorAll('head title, head meta[content]').forEach(e => { const v = e.content || e.textContent; if (J.test(v)) out.push(v); });
  return { lang: document.documentElement.lang, out: out };
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128  # the workspace fetches many files at once (see tests/test_workspace.py)


@unittest.skipUnless((SITE / "index.html").is_file() and sync_playwright, "the site or Playwright is not here")
class EnglishView(unittest.TestCase):
    def test_no_japanese_in_the_english_pages(self):
        srv = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        pages = sorted(os.path.relpath(r, SITE) for r, _, f in os.walk(SITE) if "index.html" in f)
        pages = [p for p in pages if p.split("/")[0] not in ("ja", "es", "fr", "zh")]
        self.assertGreater(len(pages), 30)
        with sync_playwright() as p:
            browser = quiet_browser.launch(p)
            for page in pages:
                with self.subTest(page=page):
                    ctx = browser.new_context(locale="ja-JP", viewport={"width": 1280, "height": 850})
                    tab = ctx.new_page()
                    tab.goto("http://127.0.0.1:%d/%s" % (srv.server_port, "" if page == "." else page + "/"))
                    if page == "workspace":
                        tab.wait_for_selector(".vs")
                    tab.wait_for_timeout(500)
                    got = tab.evaluate(SEEN)
                    ctx.close()
                    if page != "review-send":        # reached only from the Japanese review page
                        self.assertEqual(got["lang"], "en")
                    if page not in SUBJECT:
                        self.assertEqual(set(got["out"]) - ALLOWED.get(page, set()), set())
            browser.close()


if __name__ == "__main__":
    unittest.main()
