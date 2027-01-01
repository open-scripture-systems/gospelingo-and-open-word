"""Lay a built site (site/) over a checkout of the live site. Nothing on the live site is ever deleted.

    python3 scripts/site_overlay.py PATH_TO_open-word-study-site_CHECKOUT [--preview]

Every page and data file the build has is copied over the live one. What the build does not have stays as it is
(README). If the build was made with --no-workspace, the workspace and every link to it are left out.
The run fails if a file would be deleted or a permanent link (links.json) would be missing.
Run scripts/build_site.py first; this reads site/.
"""
import json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_parts

ROOT = site_parts.ROOT
SITE = os.path.join(ROOT, 'site')
README = """
## Permanent links

People outside hold links to this site, so no page here may stop working. A page is never removed. If a page moves,
the old address stays as a redirect to the new one. The list and the check live in the source repository
(links.json, scripts/check_links.py, run by make check).
"""


def read(p):
    with open(p, encoding='utf8') as f:
        return f.read()


def files(top):
    return {os.path.relpath(os.path.join(r, f), top) for r, d, fs in os.walk(top) if '.git' not in r.split(os.sep) for f in fs}


def main():
    live = sys.argv[1]
    preview = '--preview' in sys.argv
    built = read(os.path.join(SITE, 'index.html'))
    connected = bool(site_parts.feedback_config()['endpoint'])
    assert preview or connected or 'ows-feedback' not in built, 'site/ is a preview build (feedback not connected): build without --preview'
    with_ws = os.path.exists(os.path.join(SITE, 'workspace', 'index.html'))
    before = files(live)
    # Each language's strings: say which live strings change, so a release note can list them
    codes = [c for c in site_parts.CODES if c != 'en']
    for code in codes:
        new = json.loads(read(os.path.join(SITE, 'i18n', code + '.json')))
        assert len(new['books']) == 66 and len(new['bookAbbr']) == 66, code
        if not os.path.exists(os.path.join(live, 'i18n', code + '.json')):
            print('%s.json: new with this release (%d strings)' % (code, len(new['text']) + len(new['blocks'])))
            continue
        old = json.loads(read(os.path.join(live, 'i18n', code + '.json')))
        changed = sum(1 for k in ('text', 'blocks', 'grammar') for x in old[k] if x in new[k] and new[k][x] != old[k][x])
        dropped = [x for k in ('text', 'blocks', 'books', 'bookAbbr') for x in old[k] if x not in new[k]]
        print('%s.json: %d strings reworded, %d dropped %s' % (code, changed, len(dropped), [d[:40] for d in dropped[:5]]))
    if os.path.exists(os.path.join(live, 'workspace')) and with_ws:
        shutil.rmtree(os.path.join(live, 'workspace'))  # replaced whole, so a text left out of this build is gone from it
    shutil.copytree(SITE, live, dirs_exist_ok=True)
    shutil.copy(os.path.join(ROOT, 'LICENSE'), os.path.join(live, 'LICENSE'))
    # The review page is built with the site now (build_site.py runs build_public_review.py); these steps still keep its
    # translation layer the same as the tools' and are no-ops on a fresh build
    import re
    layer = re.compile(r'<script data-home="\.\./">.*?</script>\n', re.S)
    new_layer = layer.search(read(os.path.join(SITE, 'reader', 'index.html'))).group(0)
    rp = os.path.join(live, 'jpnm-review', 'index.html')
    page = read(rp)
    assert len(layer.findall(page)) == 1, 'review page: translation layer not as expected'
    page = page.replace('https://vadneyk.github.io/open-word-study-site/', 'https://open-scripture-systems.github.io/')  # 2026-11-19 move
    new_nav = site_parts.HOME_BTN.format(home='../') + '<span class="brandname">Open Word</span>'  # home button and name, 2026-11-18
    for old in ('<a href="../">Open Word Study</a>', '<a href="../">Word of God Workshop</a>', '<a href="../">Open Logos</a>', '<a href="../">Open Word</a>'):
        page = page.replace(old, new_nav)
    with open(rp, 'w', encoding='utf8') as f:
        f.write(layer.sub(lambda m: new_layer, page))
    r = read(os.path.join(live, 'README.md'))
    # the move to open-scripture-systems.github.io (2026-11-19): the live README names the new address and no longer says the old name stays
    r = r.replace('Formerly Open Word Study. The web address and this repository keep the old name so that every link keeps working.',
                  'By Open Scripture Systems, formerly Open Word Study. The earlier addresses (https://vadneyk.github.io/open-word-study-site/ and https://vadneyk.github.io/open-scripture-systems/) redirect page by page to this site.')
    r = r.replace('Live: https://vadneyk.github.io/open-word-study-site/', 'Live: https://open-scripture-systems.github.io/')
    with open(os.path.join(live, 'README.md'), 'w', encoding='utf8') as f:
        f.write(r)
    if r.startswith('# Open Word Study\n'):  # the site's name since 2026-11-18; the address and the repository keep the old name
        r = '# Open Word\n' + r[len('# Open Word Study\n'):]
        with open(os.path.join(live, 'README.md'), 'w', encoding='utf8') as f:
            f.write(r)
    # 2026-12-14: the live README carries the group's name and the three designations (text approved on the profiles page)
    import re as _re
    r = _re.sub(r'\A# [^\n]*\n', '# Open Scripture Systems\n', r, count=1)
    r = r.replace('By Open Scripture Systems, formerly Open Word Study.',
                  'The built site of Open Scripture Systems: beta products, tools and projects for reading and sharing Scripture across languages.')
    r = r.replace(' Formerly Open Logos, Word of God Workshop and Open Word Study.', '')
    r = _re.sub(r'\n## 日本語\n.*?(?=\n## |\Z)', '', r, flags=_re.S)   # English only since 2026-12-25
    with open(os.path.join(live, 'README.md'), 'w', encoding='utf8') as f:
        f.write(r)
    if '## Permanent links' not in r:
        with open(os.path.join(live, 'README.md'), 'w', encoding='utf8') as f:
            f.write(r.rstrip('\n') + '\n' + README)
    # the home page's demo videos must be on the live site after a release (the mp4 files are only in a build made on a Mac that holds them)
    for v in ('demo/demo-en.mp4', 'demo/demo-ja.mp4', 'demo/demo-en-poster.jpg', 'demo/demo-ja-poster.jpg') if site_parts.SHOW_DEMO else ():
        assert os.path.exists(os.path.join(live, v)), ('demo file missing: ' + v + ' (make them with scripts/small_demo.sh first)')
        size = os.path.getsize(os.path.join(live, v))
        assert size <= site_parts.DEMO_MAX_BYTES, ('demo file too big: %s, %d bytes (make the small ones with scripts/small_demo.sh)' % (v, size))
    after = files(live)
    gone = sorted(x for x in before - after if not x.startswith('workspace' + os.sep))
    assert not gone, ('files would be deleted', gone[:5])
    skip = [] if with_ws else ['workspace/'] + [c + '/workspace/' for c in codes]
    missing = [m for m in site_parts.check_permanent(live) if m not in skip]
    assert not missing, ('permanent links missing', missing)
    for must in ['jpnm-review/index.html'] + ['i18n/%s.json' % c for c in codes] + ['%s/index.html' % c for c in codes]:
        assert must in after, must
    print('overlay ok: %d files before, %d after, %d new; workspace %s; every permanent path present' %
          (len(before), len(after), len(after - before), 'in' if with_ws else 'left out'))


if __name__ == '__main__':
    main()
