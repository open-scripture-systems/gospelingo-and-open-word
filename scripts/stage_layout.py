"""Run the layout check (nine widths, headless Chrome) on a copy of the site: by default only on the pages this release
changes, in English and Japanese, and on two pages (the home page and one tool) in each later language of the site.

    python3 scripts/stage_layout.py [SITE_URL] [--out DIR] [--all]

SITE_URL defaults to staging (https://open-scripture-systems.github.io/staging/). The checker is the layout-check skill
(~/.claude/skills/layout-check/layout-check.mjs, or LAYOUT_CHECK=path). Prints one line per page and language, writes
the full tables and screenshots under DIR, exit code 1 if any page fails. OWS_LAYOUT_JOBS views run at once (default 3).

Which pages: scripts/ship_site.py --stage writes preview/changed.txt, the files that differ from the live site. Every
page carries its own styles and scripts inline, so a page looks different only if a file in its own folder differs, or
a shared file does (fonts, brand marks, a strings file). select_views() maps the list to views and falls back to every
view when a shared file changed or the list is missing. --all (or OWS_LAYOUT=all) checks every view.
"""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_parts

SITE = 'https://open-scripture-systems.github.io/staging/'
CHECKER = os.environ.get('LAYOUT_CHECK') or os.path.expanduser('~/.claude/skills/layout-check/layout-check.mjs')
# the pages people land on; the tool pages share one frame, so each is checked once per language
PAGES = ['', 'tools/', 'projects/', 'screen-guide/', 'workshop/', 'join/', 'updates/', 'sources/', 'lab/', 'lab/translation-benchmark/', 'lab/translation-system/',
         'reader/', 'compare/', 'word-study/', 'hebrew/', 'wheel/', 'workbench/', 'companion/', 'lens/', 'finder/',
         'factbook/', 'workspace/', 'design/', 'gospel-japanese/', 'revival/', 'why/', 'languages/', 'lessons/', 'languages/nagoya/', 'languages/mikawa/', 'learn/', 'learn/check/', 'tract/', 'words/']
# A later language (Spanish, Chinese, French) uses the same pages and the same frame, so two pages show what its words
# and its letters do to the layout: the home page (a reading page) and the reader (a tool page). Every page in every
# language would be 160 more views.
MORE_PAGES = ['', 'reader/']


# Files that cannot change how a page is laid out: lists for search engines and people, link-preview cards, and the
# redirect pages of each language (their links are checked by check_links.py).
NO_LAYOUT = ('sitemap.xml', 'llms.txt', 'robots.txt', 'README.md', 'NOTICE.md', 'LICENSE', '.nojekyll', 'og/', 'og-image.png', '.github/', 'preview/')


def all_views():
    return [(p, lang) for p in PAGES for lang in ('en', 'ja')] + [(p, c) for c in site_parts.CODES if c not in ('en', 'ja') for p in MORE_PAGES]


def select_views(changed):
    """The views a release has to look at, given the files that differ from the live site, and why.

    A file inside a page's folder: that page, in English and Japanese, and in a later language when the page is one of
    MORE_PAGES. A strings file (i18n/<code>.json, ui-<code>.json): the views of that language. Anything else that is
    not in NO_LAYOUT is shared by every page (fonts, brand marks, an unknown file), so every view is checked."""
    every = all_views()
    later = [c for c in site_parts.CODES if c not in ('en', 'ja')]
    folders = sorted([p for p in PAGES if p], key=len, reverse=True)
    picked, why = set(), {}

    def add(view, f):
        if view not in picked:
            picked.add(view)
            why[view] = f

    for f in changed:
        if any(f == n or (n.endswith('/') and f.startswith(n)) for n in NO_LAYOUT) or f.split('/')[0] in [c for c in site_parts.CODES if c != 'en']:
            continue
        m = re.match(r'i18n/([a-z-]+)\.json$', f)
        if m:
            code = m.group(1)
            for v in every:
                if v[1] == code:
                    add(v, f)
            continue
        page = '' if '/' not in f and f == 'index.html' else next((p for p in folders if f.startswith(p)), None)
        if page is None and '/' in f and os.path.isfile(os.path.join('site', f.split('/')[0], 'index.html')):
            continue  # a page of its own that is not in PAGES (jpnm-review, review-send): no layout check is kept for it
        if page is None:
            return every, {'all': f}
        m = re.search(r'ui-([a-z-]+)\.json$', f)
        if m and m.group(1) in later:
            add((page, m.group(1)), f)
            continue
        for lang in ('en', 'ja'):
            add((page, lang), f)
        if page in MORE_PAGES:
            for c in later:
                add((page, c), f)
    return [v for v in every if v in picked] + sorted(v for v in picked if v not in every), why


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    site = args[0] if args else SITE
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join('preview', 'layout')
    if not os.path.exists(CHECKER):
        sys.exit('layout check not found at %s (set LAYOUT_CHECK)' % CHECKER)
    views, listed = all_views(), os.path.join('preview', 'changed.txt')
    if '--all' in sys.argv or os.environ.get('OWS_LAYOUT') == 'all':
        print('layout check: every view (%d), as asked' % len(views))
    elif not os.path.exists(listed):
        print('layout check: every view (%d), because %s is missing' % (len(views), listed))
    else:
        with open(listed, encoding='utf8') as f:
            changed = [x.strip() for x in f if x.strip()]
        picked, why = select_views(changed)
        if 'all' in why:
            print('layout check: every view (%d), because a shared file changed: %s' % (len(views), why['all']))
        else:
            print('layout check: %d of %d views, the pages that differ from the live site (%d files differ)' % (len(picked), len(views), len(changed)))
            for v in picked:
                print('  %s?lang=%s  because %s' % (v[0] or '(home)', v[1], why[v]))
            views = picked
    if not views:
        print('0 of 0 page views failed (no page differs from the live site)')
        return 0

    def check(view):
        p, lang = view
        url = site + p + '?lang=' + lang
        d = os.path.join(out, (p.strip('/').replace('/', '_') or 'home') + '-' + lang)
        os.makedirs(d, exist_ok=True)
        code, log = 1, ''
        for attempt in (1, 2):  # headless Chrome now and then fails to start or hangs; one retry, then it counts
            try:
                r = subprocess.run(['node', '--experimental-websocket', CHECKER, url, '--out', d, '--json',
                                    os.path.join(d, 'result.json')], capture_output=True, text=True, timeout=300)
                code, log = r.returncode, r.stdout + r.stderr
            except subprocess.TimeoutExpired:
                code, log = 1, 'layout check timed out after 300 s'
            if code == 0 or '| Width |' in log:  # a real result, pass or fail
                break
        with open(os.path.join(d, 'report.md'), 'w') as f:
            f.write(log)
        print('%s %s' % ('ok  ' if code == 0 else 'FAIL', url), flush=True)
        return url if code else None

    # Each view is its own Chrome, so several run side by side: 60 views one at a time took 50 minutes on a busy Mac
    # (2026-12-09). OWS_LAYOUT_JOBS sets how many (default 3; 1 is the old behaviour).
    t0 = time.time()
    jobs = max(1, int(os.environ.get('OWS_LAYOUT_JOBS') or 3))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        bad = [u for u in pool.map(check, views) if u]
    print('%d of %d page views failed %s' % (len(bad), len(views), bad or ''))
    print('layout check took %.1f minutes' % ((time.time() - t0) / 60))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
