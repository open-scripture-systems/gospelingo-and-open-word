"""Design system lint (design/README.md). Run by make check, and by ship_site.py on the build it releases.

    python3 scripts/check_design.py                 colors in the sources; the header check too if site/ is built
    python3 scripts/check_design.py --require-site  fail if site/ is not built (ship_site.py, after its build)
    python3 scripts/check_design.py --baseline      rewrite design/color-baseline.json (only after removing colors)

1. Header controls: every page of the built site has the English, Japanese and larger text controls (data-ows-controls
   with a data-ows-control="lang" and a data-ows-control="big") and the tokens.
2. Colors: a color written as a literal (#hex, rgb(), rgba()) must be one of the values in design/tokens.css.
   Files that predate the system are listed in design/color-baseline.json with how many other colors they still have;
   that number may only go down. Any file not listed (the group's pages, the shared chrome, new pages) must have none.
"""
import json, os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
TOKENS = os.path.join(ROOT, 'design', 'tokens.css')
BASELINE = os.path.join(ROOT, 'design', 'color-baseline.json')
SOURCES = ['frontends/home/*.html', 'frontends/*/template.html', 'frontends/workspace/app.css', 'frontends/workspace/index.html',
           'design/*.html', 'design/*.css', 'scripts/site_parts.py', 'scripts/build_site.py', 'scripts/build_tract.py']
# Built pages that carry no header by design: the redirects of each language (/ja/, /es/, /zh/, /fr/), the relay page
# the review page posts through, and data.
NO_HEADER = ('ja/', 'es/', 'zh/', 'fr/', 'review-send/')
COLOR = re.compile(r'#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)')


def norm(c):
    c = c.lower().replace(' ', '')
    if c.startswith('#'):
        h = c[1:]
        if len(h) in (3, 4):
            h = ''.join(x * 2 for x in h)
        return '#' + h
    m = re.match(r'(rgba?)\((.*)\)$', c)
    if m:  # rgba(0,0,0,.25) and rgba(0, 0, 0, 0.25) are the same color
        try:
            return '%s(%s)' % (m.group(1), ','.join('%g' % float(x) for x in m.group(2).split(',')))
        except ValueError:
            return c
    return c


def literal_colors(text):
    out = []
    for m in COLOR.finditer(text):
        c = m.group(0)
        if c.startswith('#'):
            h = c[1:]
            if len(h) not in (3, 4, 6, 8):
                continue
            before = text[max(0, m.start() - 6):m.start()]
            if re.search(r'(&|href="|url\(|id=)$', before):  # entities, anchors and ids are not colors
                continue
        out.append(norm(c))
    return out


def token_colors():
    with open(TOKENS, encoding='utf8') as f:
        return set(literal_colors(f.read()))


def source_files():
    seen = []
    for pat in SOURCES:
        for p in sorted(glob.glob(os.path.join(ROOT, pat))):
            r = os.path.relpath(p, ROOT)
            if r != 'design/tokens.css' and r not in seen:
                seen.append(r)
    return seen


def count_off_token(path, allowed):
    with open(os.path.join(ROOT, path), encoding='utf8') as f:
        text = f.read()
    if path.endswith('.html'):  # a #fragment in a link or an HTML entity is not a color: drop attribute values that are links
        text = re.sub(r'(?:href|src|id|for|aria-controls)="[^"]*"', '', text)
    return [c for c in literal_colors(text) if c not in allowed]


def check_colors(write_baseline=False):
    allowed = token_colors()
    base = {}
    if os.path.exists(BASELINE):
        with open(BASELINE, encoding='utf8') as f:
            base = json.load(f)['files']
    problems, counts = [], {}
    for path in source_files():
        off = count_off_token(path, allowed)
        counts[path] = len(off)
        limit = base.get(path, 0)
        if len(off) > limit:
            sample = sorted(set(off))[:6]
            problems.append('%s: %d color(s) not in design/tokens.css (allowed %d), e.g. %s' % (path, len(off), limit, ', '.join(sample)))
        elif len(off) < limit:
            print('check_design: %s is down to %d colors outside the tokens (baseline %d): run --baseline to lock it in' % (path, len(off), limit))
    if write_baseline:
        keep = {p: n for p, n in counts.items() if n}
        with open(BASELINE, 'w', encoding='utf8') as f:
            json.dump({'_readme': 'Colors outside design/tokens.css still in files that predate the design system. Each number may only go '
                       'down (scripts/check_design.py). A file not listed must have none.', 'files': keep}, f, indent=1, sort_keys=True)
            f.write('\n')
        print('check_design: baseline written (%d files, %d colors)' % (len(keep), sum(keep.values())))
        return []
    return problems


def built_pages():
    for r, ds, fs in os.walk(SITE):
        rel = os.path.relpath(r, SITE)
        rel = '' if rel == '.' else rel.replace(os.sep, '/') + '/'
        if rel.startswith(NO_HEADER) or '/data/' in '/' + rel or rel.startswith('workspace/vendor') or rel.startswith('brand'):
            ds[:] = []
            continue
        if 'index.html' in fs:
            yield rel, os.path.join(r, 'index.html')


def check_header(require):
    if not require:
        # a site/ left from an older build would fail here; the release build runs this with --require-site
        print('check_design: header check runs on the release build (ship_site.py, --require-site)')
        return []
    if not os.path.exists(os.path.join(SITE, 'index.html')):
        if require:
            return ['site/ is not built: the header check needs the build (scripts/build_site.py)']
        print('check_design: site/ not built, header check skipped (ship_site.py runs it on the release build)')
        return []
    problems, n = [], 0
    for rel, path in built_pages():
        with open(path, encoding='utf8') as f:
            s = f.read()
        if 'http-equiv="refresh"' in s or 'location.replace(' in s[:2000]:
            continue  # a redirect page
        n += 1
        miss = [what for what, needle in (('the header controls', 'data-ows-controls'), ('the language buttons', 'data-ows-control="lang"'),
                                          ('the larger text button', 'data-ows-control="big"'), ('the tokens', '<!-- ows-tokens'))
                if needle not in s]
        if miss:
            problems.append('site/%sindex.html lacks %s' % (rel, ', '.join(miss)))
    print('check_design: %d built pages checked for the EN / JA / larger text controls' % n)
    return problems


def main():
    problems = check_colors('--baseline' in sys.argv) + check_header('--require-site' in sys.argv)
    for p in problems:
        print('check_design: ' + p, file=sys.stderr)
    if problems:
        sys.exit('check_design: %d problem(s). See design/README.md.' % len(problems))
    print('check_design: ok')


if __name__ == '__main__':
    main()
