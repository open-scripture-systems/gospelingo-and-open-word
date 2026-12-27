"""The command box of Open Word: what a reader types, and where it goes. frontends/workspace/bibleref.js with the vendored
bible-passage-reference-parser, and command() of app.js. Needs Node, no download."""
import json, os, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.join(ROOT, 'frontends', 'workspace')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import workspace_books  # noqa: E402

LOAD = r"""
const fs = require('fs'), ws = process.argv[1], input = JSON.parse(fs.readFileSync(0, 'utf8'));
global.window = {};
new Function('load', fs.readFileSync(ws + '/bibleref.js', 'utf8').replace(/import\(/g, 'load('))(p => import('file://' + ws + '/' + p.replace('./', '')));
global.WSRef = window.WSRef;
"""
READ = LOAD + r"""
(async () => {
  const out = [];
  for (const [lang, names, typed] of input) for (const q of typed) {
    const r = await WSRef.read(q, { names, book: 'Jhn', lang });
    out.push(r && [r.book, r.ch, r.v]);
  }
  console.log(JSON.stringify(out));
})();
"""
COMMAND = LOAD + r"""
const src = fs.readFileSync(ws + '/app.js', 'utf8'), a = src.indexOf('  var nameKey ='), b = src.indexOf('  function look(q)');
const code = src.slice(a, src.indexOf('\n  }\n', b) + 5);
(async () => {
  const all = [];
  for (const [lang, typed] of input.typed) {
    const out = [];
    const env = {
      manifest: { texts: { bsb: { lang: 'en' }, web: { lang: 'en' }, spa: { lang: 'es' }, cmn: { lang: 'zh' }, urd: { lang: 'ur' } }, alias: input.names, books: { Jhn: { chapters: 21, verses: { 1: 51, 3: 36 } }, Jud: { chapters: 1, verses: { 1: 25 } } } },
      OV: { es: { books: JSON.parse(fs.readFileSync(ws + '/ui-es.json', 'utf8')).books } }, state: { lang, book: 'Jhn', v: 1 },
      view: 'A', routeSet: 'A', use: (s, f) => f(), fail: e => out.push('fail ' + e.message),
      lex: {}, lexAlign: null, dock: null, readIn: () => input.view || '', passageInFront() {}, overlaid: () => ['es', 'zh', 'fr'].includes(lang), ITEM: {}, say: m => { if (m) out.push('say ' + m); }, t: k => k,
      go: (b, c, v) => { out.push('go ' + b + ' ' + c + ':' + v); }, selectWord() {}, setPanelSet() {}, J: () => 'kougo',
      own: () => ({ en: 'bsb', es: 'pdt', zh: 'ccb' })[lang] || '', api: { search: (q, text) => { out.push('search ' + q + (input.texts ? ' in ' + text : '')); } } };
    const command = new Function(...Object.keys(env), code + '; return command;')(...Object.values(env));
    await Promise.all([].concat(typed).map(q => command(q)));
    all.push(out);
  }
  console.log(JSON.stringify(all));
})();
"""


def node(script, data):
    r = subprocess.run(['node', '-e', script, WS], input=json.dumps(data), capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


def names():
    nt = workspace_books.table()[1]
    return dict(workspace_books.ot_table(set(nt))[1], **nt)


def overlay(lang):
    with open(os.path.join(WS, 'ui-%s.json' % lang), encoding='utf8') as f:
        books = json.load(f)['books']
    return {workspace_books.key(n): code for code, ns in books.items() for n in ns if n}


@unittest.skipUnless(shutil.which('node'), 'node not installed')
class Read(unittest.TestCase):
    def test_every_name_the_workspace_knows_opens_its_book(self):
        """Every name and every way to write chapter and verse that worked before the library came (2026-12-23) works with it."""
        one = {'Oba', 'Phm', '2Jn', '3Jn', 'Jud'}
        for lang, table in [('en', names())] + [(l, dict(names(), **overlay(l))) for l in ('es', 'zh', 'fr')]:
            typed, want = [], []
            for name, code in table.items():
                gap, ch = ' ' if name[-1].isdigit() else '', 1 if code in one else 3
                for form, v in (('%s%d:16', 16), ('%s%d章16節', 16), (' %.0s%d.16', 16), (' %.0s%d,16', 16), (' %.0s%d', 0)):
                    typed.append(name + form % (gap, ch))
                    want.append([code, ch, v])
            got = node(READ, [[lang, table, typed]])
            wrong = [(q, g, w) for q, g, w in zip(typed, got, want) if g != w]
            self.assertEqual(wrong[:10], [], '%s: %d of %d' % (lang, len(wrong), len(typed)))

    def test_what_the_library_adds(self):
        cases = {'John 3:16-18': ['Jhn', 3, 16], 'John 3:16\u201318': ['Jhn', 3, 16], 'John 3:16 - 18': ['Jhn', 3, 16], 'ヨハネ3章16-18節': ['Jhn', 3, 16],
                 'ヨハネ 3章': ['Jhn', 3, 0], 'John chapter 3 verse 16': ['Jhn', 3, 16], '约翰福音3章16节': ['Jhn', 3, 16], 'یوحنا ۳:۱۶': ['Jhn', 3, 16],
                 'رُومیوں 8:28': ['Rom', 8, 28], 'John 3:16; Rom 5:8': ['Jhn', 3, 16], '3:16': ['Jhn', 3, 16], '16': ['Jhn', 16, 0], 'Jude 5': ['Jud', 1, 5],
                 'ヨハネ 3.16': ['Jhn', 3, 16], 'ヨハネ1 3:16': ['1Jn', 3, 16]}
        self.assertEqual(dict(zip(cases, node(READ, [['en', names(), list(cases)]]))), cases)

    def test_words_to_search_for_are_not_places(self):
        typed = ['40 days', 'is 2 cool', '2 fish', 'love 3', 'Foo 3', 'John', 'John 0', '5 loaves and 2 fish']
        self.assertEqual(node(READ, [['en', names(), typed]]), [None] * len(typed))


@unittest.skipUnless(shutil.which('node'), 'node not installed')
class CommandBox(unittest.TestCase):
    def test_where_it_goes(self):
        cases = [(('en', 'John'), ['go Jhn 1:1']), (('es', 'Juan 3:16'), ['go Jhn 3:16']), (('es', 'Juan'), ['go Jhn 1:1']),
                 (('en', 'John 3:16-18'), ['go Jhn 3:16']), (('en', 'John 3:99'), ['go Jhn 3:36']), (('en', 'John 99'), ['say notFound John 99']),
                 (('en', 'Foo 3'), ['say notFound Foo 3']), (('en', '40 days'), ['search 40 days']), (('en', 'living water'), ['search living water']),
                 (('en', 'Jude 5'), ['go Jud 1:5'])]
        got = node(COMMAND, {'names': names(), 'typed': [c[0] for c in cases]})
        self.assertEqual(got, [c[1] for c in cases])

    def test_words_are_searched_in_the_bible_of_the_page(self):
        cases = [(('en', 'living water'), 'bsb'), (('es', 'agua viva'), 'pdt'), (('ja', 'living water'), 'bsb'), (('ja', '永遠の命'), 'kougo'),
                 (('zh', '永生'), 'ccb'), (('zh', 'living water'), 'bsb'), (('es', '永遠'), 'kougo'), (('en', 'いのち'), 'kougo')]
        got = node(COMMAND, {'names': names(), 'texts': True, 'typed': [c[0] for c in cases]})
        self.assertEqual(got, [['search %s in %s' % (c[0][1], c[1])] for c in cases])

    def test_words_are_searched_in_the_bible_in_view(self):
        for view, lang, words, want in (('web', 'en', 'living water', 'web'), ('spa', 'es', 'agua viva', 'spa'), ('cmn', 'zh', '永生', 'cmn'), ('urd', 'en', 'زندگی', 'urd'),
                                        ('bsb', 'es', 'agua viva', 'pdt'), ('urd', 'en', 'living water', 'bsb'), ('web', 'ja', 'living water', 'web'), ('cmn', 'zh', 'living water', 'bsb')):
            got = node(COMMAND, {'names': names(), 'texts': True, 'view': view, 'typed': [[lang, words]]})
            self.assertEqual(got, [['search %s in %s' % (words, want)]], (view, lang))

    def test_the_last_thing_typed_wins(self):
        self.assertEqual(node(COMMAND, {'names': names(), 'typed': [['en', ['John 3:16', 'Jude 5']]]}), [['go Jud 1:5']])


class Files(unittest.TestCase):
    def test_the_library_is_fetched_only_when_needed(self):
        with open(os.path.join(WS, 'index.html'), encoding='utf8') as f:
            page = f.read()
        self.assertNotIn('bcv-parser', page)
        self.assertLess(page.index('bibleref.js'), page.index('"app.js"'))
        for f in ['bcv_parser.js', 'LICENSE.md'] + ['lang/%s.js' % l for l in ('en', 'ja', 'zh', 'es', 'fr', 'ur')]:
            self.assertTrue(os.path.exists(os.path.join(WS, 'vendor', 'bcv-parser', f)), f)


if __name__ == '__main__':
    unittest.main()
