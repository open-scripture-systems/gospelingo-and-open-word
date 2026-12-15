"""Write frontends/yv/versions.json: every Bible licensed to the Open Scripture Systems app on the YouVersion Platform,
as metadata only (id, abbreviation, title, language, licence). Never passage text.

Left out on purpose:
- Biblica (licence 2): its agreement asks for a written description, approved by Biblica, before its text is shown
  beside other content, which the reader's verse panel does. Add it after that approval.
- Lockman (licence 3): its agreement asks for the site addresses to be sent to Lockman and a yearly report.
- Anything in no licence (for example the 1955 Colloquial Japanese, which the site already has from its public-domain
  source).

Run with the key in the environment (it is read from the macOS Keychain on the K20 Mac, never written anywhere):
    YVP_APP_KEY="$(security find-generic-password -a open-scripture-systems -s youversion-platform-app-key -w)" \\
        python3 scripts/yv_versions.py
"""
import json
import os
import sys
import urllib.parse
import urllib.request

API = 'https://api.youversion.com/v1'
EXCLUDED_LICENCES = {2: 'Biblica', 3: 'Lockman'}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frontends', 'yv', 'versions.json')

README = ("The YouVersion Platform versions an Open Scripture Systems page may show (frontends/yv/yv.js refuses any other): "
          "every Bible licensed to the Open Scripture Systems app, except Biblica (needs Biblica's written approval before "
          "its text sits beside other content) and Lockman (needs the site addresses sent and a yearly report). Written by "
          "scripts/yv_versions.py from the Licenses and Bibles APIs. Metadata only: never put passage text in this file. "
          "Each passage is shown with the attribution the API gives for its version; a version with none is not shown.")


def get(path, key):
    req = urllib.request.Request(API + path, headers={'X-YVP-App-Key': key, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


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
                             'licence': licence_of[b['id']]})
        token = page.get('next_page_token')
        if not token:
            break
    rows.sort(key=lambda r: (r['language'], r['title'].lower()))
    with open(OUT, 'w', encoding='utf8') as f:
        f.write('{\n "_readme": ' + json.dumps(README, ensure_ascii=False) + ',\n "versions": [\n')
        f.write(',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows))
        f.write('\n ],\n "excluded_ids": ' + json.dumps(sorted(blocked)) + '\n}\n')
    print(f'{len(rows)} versions in {len({r["language"] for r in rows})} languages -> {OUT}')


if __name__ == '__main__':
    main()
