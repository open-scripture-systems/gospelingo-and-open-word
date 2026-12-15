"""Search and AI-answer basics that every release keeps (Kentaro, 2026-12-15: "SEO and GEO はその提案で進めて").

The master's proposal he approved: no full SEO/GEO pass while the site rework goes on; the page basics go into the
automatic checks instead. Each indexable page of the built site has one <title> and one meta description, unique on the
site, one canonical URL, hreflang for each language version (reciprocal, with x-default), and is listed in sitemap.xml;
robots.txt names the sitemap and llms.txt keeps its H1 and summary line.

The page checks are the hub's own checker, copied as tests/check_seo.py (docs/seo-geo-checklist.md in the hub says each
repo keeps a copy and calls it from make check). It runs against a local server of site/ that stands in for the live
site. Only the ids in GATE fail the build; the checker's other findings are printed for reading. Uniqueness and sitemap
coverage are checked here because the checker looks at one page at a time."""
import collections, glob, html, json, os, re, subprocess, sys, threading, unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
LIVE = 'https://open-scripture-systems.github.io/'
GATE = {'http-200', 'title', 'meta-description', 'canonical', 'hreflang-self', 'hreflang-reciprocal', 'hreflang-x-default',
        'sitemap', 'robots-sitemap-line', 'robots-host-root', 'llms-txt', 'llms-txt-no-em-dash', 'html-parse'}
# Indexable pages that sitemap.xml leaves out on 2026-12-15, reported to the master, not changed here: whether each joins
# the sitemap or gets noindex is a decision about the page. A page added to this list needs the same report.
NOT_IN_SITEMAP_2026_12_15 = {'design/', 'jpnm-review/', 'lab/', 'learn/check/'}


def built_pages():
    """{folder: html} for every page a search engine may index: not a redirect, not noindex."""
    out = {}
    for f in sorted(glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True)):
        s = open(f, encoding='utf8', errors='replace').read()
        if re.search(r'http-equiv="refresh"', s, re.I) or re.search(r'<meta[^>]+noindex', s, re.I):
            continue
        rel = os.path.relpath(os.path.dirname(f), SITE).replace(os.sep, '/')
        out['' if rel == '.' else rel + '/'] = s
    return out


def sitemap():
    with open(os.path.join(SITE, 'sitemap.xml'), encoding='utf8') as f:
        return {u.split('?')[0] for u in re.findall(r'<loc>([^<]+)</loc>', f.read())}


@unittest.skipUnless(os.path.exists(os.path.join(SITE, 'sitemap.xml')), 'needs the built site (make pages)')
class SeoGate(unittest.TestCase):
    def test_every_indexable_page_is_in_the_sitemap(self):
        missing = {p for p in built_pages() if LIVE + p not in sitemap()} - NOT_IN_SITEMAP_2026_12_15
        self.assertFalse(missing, 'indexable pages missing from sitemap.xml: %s' % sorted(missing))

    def test_titles_and_descriptions_are_unique(self):
        titles, descs = collections.defaultdict(list), collections.defaultdict(list)
        for p, s in built_pages().items():
            t = re.findall(r'<title>(.*?)</title>', s, re.S)
            d = re.findall(r'<meta name="description" content="([^"]*)"', s)
            self.assertEqual((len(t), len(d)), (1, 1), p)
            titles[html.unescape(t[0].strip())].append(p)
            descs[d[0]].append(p)
        self.assertFalse({k: v for k, v in titles.items() if len(v) > 1}, 'duplicate titles')
        self.assertFalse({k: v for k, v in descs.items() if len(v) > 1}, 'duplicate descriptions')

    def test_page_basics_pass_the_seo_checker(self):
        handler = partial(SimpleHTTPRequestHandler, directory=SITE)
        SimpleHTTPRequestHandler.log_message = lambda *a: None
        srv = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        local = 'http://127.0.0.1:%d/' % srv.server_address[1]

        def check(urls):
            r = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'check_seo.py'), *urls, '--live-base', LIVE, '--json'],
                               capture_output=True, text=True, timeout=600)
            pages = json.loads(r.stdout)
            self.assertEqual(len(pages), len(urls))
            return {p['url']: [x for x in p['results'] if x['status'] == 'FAIL' and x['id'] in GATE] for p in pages}, pages

        try:
            urls = [u.replace(LIVE, local) for u in sorted(sitemap())]
            failed, pages = check(urls)
            again = [u for u in urls if failed[u]]
            if again:  # a busy machine can drop a request to the local server (2026-12-15: robots.txt "missing" on 2 of 31
                failed.update(check(again)[0])  # pages while the same build passed in staging); a real fault fails twice
        finally:
            srv.shutdown()
        fails = ['%s %s: %s' % (u.replace(local, '/'), x['id'], x['detail']) for u in urls for x in failed[u]]
        other = collections.Counter((x['id'], x['status']) for p in pages for x in p['results']
                                    if x['status'] in ('FAIL', 'WARN') and x['id'] not in GATE)
        if other:
            print('\nseo checker, not gating:', ', '.join('%s %s x%d' % (k[0], k[1], n) for k, n in sorted(other.items())))
        self.assertFalse(fails, '\n'.join(fails))


if __name__ == '__main__':
    unittest.main()
