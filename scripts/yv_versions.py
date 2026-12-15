"""Write frontends/yv/versions.json: every Bible licensed to the Open Scripture Systems app on the YouVersion Platform,
as metadata only (id, abbreviation, title, language, licence). Never passage text.

Left out on purpose:
- Biblica (licence 2): its agreement asks for a written description, approved by Biblica, before its text is shown
  beside other content, which the reader's verse panel does. Add it after that approval.
- Lockman (licence 3) is included: its URL notice was sent on 2026-12-15, yv.js adds the lockman.org link it asks
  for, and a yearly report of copies is due each February (hub ledger).
- Anything in no licence (for example the 1955 Colloquial Japanese, which the site already has from its public-domain
  source).

Run with the key in the environment (it is read from the macOS Keychain on the K20 Mac, never written anywhere):
    YVP_APP_KEY="$(security find-generic-password -a open-scripture-systems -s youversion-platform-app-key -w)" \\
        python3 scripts/yv_versions.py
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = 'https://api.youversion.com/v1'
EXCLUDED_LICENCES = {2: 'Biblica'}  # Lockman (3) is in since its URL notice was sent on 2026-12-15
# The 66 books in canonical order; a version's 'books' is a hex bit mask over this list, so the reader offers only the
# versions that have the book being read.
BOOKS = ('GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS '
         'JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT '
         'PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV').split()


def attribution(meta):
    return ((meta.get('copyright') or '').strip() or (meta.get('promotional_content') or '').strip())


def mask(books):
    have = set(books or [])
    return format(sum(1 << i for i, b in enumerate(BOOKS) if b in have), 'x')
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frontends', 'yv', 'versions.json')

README = ("The YouVersion Platform versions an Open Scripture Systems page may show (frontends/yv/yv.js refuses any other): "
          "every Bible licensed to the Open Scripture Systems app, except Biblica (needs Biblica's written approval before "
          "its text sits beside other content). Lockman versions carry a lockman.org link (yv.js). Written by "
          "scripts/yv_versions.py from the Licenses and Bibles APIs. Metadata only: never put passage text in this file. "
          "Each passage is shown with the attribution the API gives for its version; a version with none is not shown.")


def get(path, key, tries=8):
    """One API call; on 429 (rate limit, shared with the live site's readers) waits as told and tries again."""
    req = urllib.request.Request(API + path, headers={'X-YVP-App-Key': key, 'Accept': 'application/json'})
    for n in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == tries - 1:
                raise
            time.sleep(float(e.headers.get('Retry-After') or 2 ** n))


def main():
    key = os.environ.get('YVP_APP_KEY', '').strip()
    if not key:
        sys.exit('YVP_APP_KEY is not set (see the docstring)')
    licence_of = {}
    for lic in get('/licenses?page_size=100', key)['data']:
        if lic['id'] in EXCLUDED_LICENCES:
            continue
        for b in lic['bible_ids']:
            licence_of.setdefault(b, lic['name'].split(' Fast-track')[0].split(' License')[0])
    blocked = set()
    for lic in get('/licenses?page_size=100', key)['data']:
        if lic['id'] in EXCLUDED_LICENCES:
            blocked.update(lic['bible_ids'])
    rows, token = [], None
    while True:
        q = {'language_ranges[]': '*', 'page_size': '99'}
        if token:
            q['page_token'] = token
        page = get('/bibles?' + urllib.parse.urlencode(q), key)
        for b in page['data']:
            if b['id'] in licence_of and b['id'] not in blocked:
                rows.append({'id': b['id'], 'abbreviation': b.get('localized_abbreviation') or b['abbreviation'],
                             'title': b.get('localized_title') or b['title'], 'language': b['language_tag'],
                             'licence': licence_of[b['id']], 'books': mask(b.get('books'))})
        token = page.get('next_page_token')
        if not token:
            break
    # The list endpoint leaves copyright empty and the single-version endpoint has it, but asking for all 1,410 uses the
    # app key's request allowance, which the live site's readers share (2026-12-15: a full pass got 429, retry-after 300 s,
    # for every reader). So the reader checks attribution when a version is chosen and drops one that has none.
    rows = [r for r in rows if r['books'] != '0']
    rows.sort(key=lambda r: (r['language'], r['title'].lower()))
    with open(OUT, 'w', encoding='utf8') as f:
        f.write('{\n "_readme": ' + json.dumps(README, ensure_ascii=False) + ',\n "versions": [\n')
        f.write(',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows))
        f.write('\n ],\n "book_order": ' + json.dumps(BOOKS) + ',\n "excluded_ids": ' + json.dumps(sorted(blocked)) + '\n}\n')
    print(f'{len(rows)} versions in {len({r["language"] for r in rows})} languages -> {OUT}')


if __name__ == '__main__':
    main()
