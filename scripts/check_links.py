"""Check that every permanent link still answers. See links.json and docs/LINKS.md.

    python3 scripts/check_links.py            the live site and the shared artifact links
    python3 scripts/check_links.py --dir DIR  a built site folder instead (no network)
    python3 scripts/check_links.py --all      also the paths marked not_live_yet (use after they are published)
    python3 scripts/check_links.py --site URL another copy of the site, such as staging (artifact links are skipped)

Exit code 1 if any link fails. A path that was moved must answer through its redirect page.
"""
import time
from concurrent.futures import ThreadPoolExecutor
import os, sys, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_parts

UA = {'User-Agent': 'Mozilla/5.0 (link check)'}


def get(url, tries=3):
    # a single 503 or dropped connection from the host is retried; a lasting failure is still reported
    for n in range(tries):
        code, body = _get(url)
        if code == 200 or 400 <= code < 500 or n == tries - 1:
            return code, body
        time.sleep(5 * (n + 1))


def _get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            return r.status, r.read(400000).decode('utf8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:  # no network, DNS, timeout
        return 0, str(e)


def main():
    L = site_parts.links()
    if '--dir' in sys.argv:
        d = sys.argv[sys.argv.index('--dir') + 1]
        missing = site_parts.check_permanent(d)
        skip = [] if '--all' in sys.argv else L['not_live_yet']
        missing = [m for m in missing if m not in skip]
        print('%s: %d permanent paths, %d missing %s' % (d, len(L['permanent']), len(missing), missing or ''))
        return 1 if missing else 0
    site = sys.argv[sys.argv.index('--site') + 1] if '--site' in sys.argv else L['site']
    bad = 0
    live_extra = [x for x in ('sitemap.xml', 'llms.txt', 'ja/jpnm-review/') if '--after' in sys.argv]  # new with the release just made
    def one(p):
        """(line to print, 1 if it failed) for one permanent path."""
        if p in L['not_live_yet'] and '--all' not in sys.argv and p not in live_extra:
            return 'wait  %s (not published yet)' % p, 0
        code, body = get(site + p)
        ok = code == 200 and (not p.endswith('/') and '?' not in p and p != '' or ('Open Word' in body or 'Open Logos' in body or 'Word of God Workshop' in body or 'みことば工房' in body or 'Open Word Study' in body) or 'Freedom Bible' in body)
        if ok and p == '' and '--after' in sys.argv:
            ok = 'ows-seo' in body  # the page being served is the new build, not a cached older one
        if p in L['redirects']:  # a page that moved holds only the way to its new address, and that address answers
            to = L['redirects'][p]
            ok = code == 200 and '../%s"' % to in body and get(site + to)[0] == 200
            return '%s %s %s -> %s' % ('ok   ' if ok else 'FAIL ', code, site + p, to), int(not ok)
        for lc in [c for c, _, _ in site_parts.ALL_LANGS if c != 'en']:
            if p.startswith(lc + '/') and p.endswith('/'):
                # the /ja/, /es/ ... paths are redirect pages into that language's view; their text is in that language,
                # so the names looked for above need not be there (2026-12-14: 87 false failures on staging)
                ok = code == 200 and '?lang=' + lc in body
            if p == '?lang=' + lc and ok:  # the page knows the language and its strings file answers
                ok = ('owsja' in body if lc == 'ja' else '"%s"' % lc in body and 'ows-lang-' in body) and get(site + 'i18n/%s.json' % lc)[0] == 200
        return '%s %s %s' % ('ok   ' if ok else 'FAIL ', code, site + p), int(not ok)

    # the paths are independent, so several are asked for at once: 187 one after another took minutes (2026-12-14)
    with ThreadPoolExecutor(max_workers=max(1, int(os.environ.get('OWS_LINK_JOBS') or 8))) as pool:
        for line, failed in pool.map(one, L['permanent']):
            print(line)
            bad += failed
    for a in ([] if '--site' in sys.argv else L['artifacts']):
        code, _ = get(a['url'])
        ok = code == 200
        bad += not ok
        print('%s %s %s (answers only: an artifact page cannot be read from outside a browser)' % ('ok   ' if ok else 'FAIL ', code, a['url']))
    print('%d failed' % bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
