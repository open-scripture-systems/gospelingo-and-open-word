"""Write the redirect site for the old address (VadneyK/open-word-study-site) after the move to open-scripture-systems.

    python3 scripts/make_redirects.py site OUT_DIR

For every page in the built site (each folder with an index.html, the /ja/ pages too) it writes a page at the same
path that sends the reader to the same path on the new site, keeping the query (?lang=ja) and the #hash, plus a
404.html that does the same for any other path. GitHub Pages does not redirect after a repository is renamed, and a
seminary professor and his students hold the old links, so this site stays up.
"""
import html
import os
import sys

NEW = 'https://open-scripture-systems.github.io/'
# the old project path this redirect site serves: /open-word-study-site/ (until 2026-11-19) or /open-scripture-systems/
# (2026-11-19, before the move into the open-scripture-systems organization); set with OWS_OLD_PREFIX
OLD_PREFIX = os.environ.get('OWS_OLD_PREFIX', '/open-word-study-site/')
PAGE = '''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>みんなのみことばは移転しました / Open Bible has moved</title>
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={url}">
<script>
(function () {{
  var p = location.pathname, i = p.indexOf('{old}');
  var rest = i >= 0 ? p.slice(i + {n}) : '';
  location.replace('{new}' + rest + location.search + location.hash);
}})();
</script>
<style>body{{font:17px/1.7 system-ui,-apple-system,"Hiragino Sans",sans-serif;margin:2em auto;max-width:36em;padding:0 16px;color:#1c1917;background:#fff}}a{{color:#24614a}}</style>
</head>
<body>
<p>みんなのみことば（Open Bible）は新しいアドレスに移りました。自動で移動しない場合は、こちらを押してください。</p>
<p>Open Bible has moved. If you are not taken there, open the new address:</p>
<p><a href="{url}">{url}</a></p>
</body>
</html>
'''


def page(rel):
    url = NEW + rel
    return PAGE.format(url=html.escape(url), old=OLD_PREFIX, n=len(OLD_PREFIX), new=NEW)


def main():
    site, out = sys.argv[1], sys.argv[2]
    # the pages to cover: every index.html in the built site, plus any listed in an extra file (one path a line, as
    # the live repository's tree lists them, e.g. jpnm-review/index.html), so a page only the live site has is kept
    rels = set()
    for root, dirs, files in os.walk(site):
        if 'index.html' in files:
            r = os.path.relpath(root, site)
            rels.add('' if r == '.' else r.replace(os.sep, '/') + '/')
    if len(sys.argv) > 3:
        for line in open(sys.argv[3], encoding='utf8'):
            line = line.strip()
            if line.endswith('index.html'):
                rels.add(line[:-len('index.html')])
    n = 0
    for rel in sorted(rels):
        os.makedirs(os.path.join(out, rel), exist_ok=True)
        open(os.path.join(out, rel, 'index.html'), 'w', encoding='utf8').write(page(rel))
        n += 1
    open(os.path.join(out, '404.html'), 'w', encoding='utf8').write(page(''))
    open(os.path.join(out, '.nojekyll'), 'w').close()
    open(os.path.join(out, 'README.md'), 'w', encoding='utf8').write(
        '# ' + OLD_PREFIX.strip('/') + ' (moved)\n\nOpen Bible (みんなのみことば) moved to ' + NEW + ' (Open Scripture Systems).\n'
        'Every page here sends the reader to the same page there, keeping ?lang=ja and the #hash. Source: '
        'https://github.com/open-scripture-systems/gospelingo-and-open-word (scripts/make_redirects.py).\n')
    print(n, 'pages and 404.html written to', out)


if __name__ == '__main__':
    main()
