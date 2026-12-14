"""Run the layout check (nine widths, headless Chrome) on the main pages of a copy of the site, in English and Japanese,
and on two pages (the home page and one tool) in each later language of the site.

    python3 scripts/stage_layout.py [SITE_URL] [--out DIR]

SITE_URL defaults to staging (https://open-scripture-systems.github.io/staging/). The checker is the layout-check skill
(~/.claude/skills/layout-check/layout-check.mjs, or LAYOUT_CHECK=path). Prints one line per page and language, writes
the full tables and screenshots under DIR, exit code 1 if any page fails. OWS_LAYOUT_JOBS views run at once (default 3).
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_parts

SITE = 'https://open-scripture-systems.github.io/staging/'
CHECKER = os.environ.get('LAYOUT_CHECK') or os.path.expanduser('~/.claude/skills/layout-check/layout-check.mjs')
# the pages people land on; the tool pages share one frame, so each is checked once per language
PAGES = ['', 'tools/', 'projects/', 'workshop/', 'join/', 'updates/', 'sources/', 'lab/', 'lab/translation-benchmark/', 'lab/translation-system/',
         'reader/', 'compare/', 'word-study/', 'hebrew/', 'wheel/', 'workbench/', 'companion/', 'lens/', 'finder/',
         'factbook/', 'workspace/', 'design/', 'gospel-japanese/', 'revival/', 'why/', 'languages/', 'lessons/', 'languages/nagoya/', 'languages/mikawa/', 'learn/', 'learn/check/', 'tract/']
# A later language (Spanish, Chinese, French) uses the same pages and the same frame, so two pages show what its words
# and its letters do to the layout: the home page (a reading page) and the reader (a tool page). Every page in every
# language would be 160 more views.
MORE_PAGES = ['', 'reader/']


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    site = args[0] if args else SITE
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join('preview', 'layout')
    if not os.path.exists(CHECKER):
        sys.exit('layout check not found at %s (set LAYOUT_CHECK)' % CHECKER)
    views = [(p, lang) for p in PAGES for lang in ('en', 'ja')] + [(p, c) for c in site_parts.CODES if c not in ('en', 'ja') for p in MORE_PAGES]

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
    jobs = max(1, int(os.environ.get('OWS_LAYOUT_JOBS') or 3))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        bad = [u for u in pool.map(check, views) if u]
    print('%d of %d page views failed %s' % (len(bad), len(views), bad or ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
