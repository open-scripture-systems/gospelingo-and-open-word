"""The tract card (scripts/build_tract.py), its gospel text (data/tract/gospel.json) and its page (frontends/home/tract.html).

1. The type chart is PokeAPI's table with the mobile game's multipliers (game facts, constants in build_tract.GO).
2. Neither the cards nor the page name the game, its makers or a character.
3. The front of every card prints the approved gospel text, with no URL, QR code or site name, at readable sizes,
   inside the card.
4. Every Bible verse is the source text, unaltered.
"""
import html, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_tract  # noqa: E402

CARDS = os.path.join(ROOT, 'frontends', 'tract', 'cards')
PAGE = os.path.join(ROOT, 'frontends', 'home', 'tract.html')
KOUGO = os.path.join(ROOT, 'data', 'raw', 'jpn-kougo', 'jpn-kougo.osis.xml')
BSB = os.path.expanduser('~/coding/chapter-and-verse/sources/BSB.json')  # SOURCES.md, BSB row: not committed here
BANNED = re.compile(r'pok[eé]mon|ポケモン|ポケットモンスター|nintendo|任天堂|ニンテンドー|niantic|ナイアンティック|game ?freak|ゲームフリーク|'
                    r'pikachu|ピカチュウ|creatures inc|株式会社ポケモン', re.I)
JA = ['ノーマル', 'かくとう', 'ひこう', 'どく', 'じめん', 'いわ', 'むし', 'ゴースト', 'はがね',
      'ほのお', 'みず', 'くさ', 'でんき', 'エスパー', 'こおり', 'ドラゴン', 'あく', 'フェアリー']
# The lines Kentaro approved on 2026-12-06 (a believer follows Jesus as Lord), pinned so an edit cannot drop them.
APPROVED = {
    'ja': {'step4': 'イエスさまを救い主として信じる、人生の主としてお従いするなら、だれでも受け取ることができます。',
           'prayer': 'わたしの罪をゆるしてください。これからはイエスさまを主として従います。これからの人生を導いてください。',
           'last': 'もっと知りたいときは、このカードをくれた人に聞いてください。',
           'refs': ['ヨハネ3:16', 'ローマ6:23', 'ローマ5:8 / Iコリント15:3-4', 'ローマ10:9']},
    'en': {'step4': 'Anyone who trusts Jesus as their Savior and follows him as Lord can receive it.',
           'prayer': 'Please forgive my sins. From now on I will follow Jesus as Lord. Please lead my life from now on.',
           'last': 'If you want to know more, ask the person who gave you this card.',
           'refs': ['John 3:16', 'Romans 6:23', 'Romans 5:8 / 1 Corinthians 15:3-4', 'Romans 10:9']},
}


def text(face):
    """What a reader sees on a face: tags and break points removed, entities read."""
    return html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<(style|script)[^>]*>.*?</\1>', '', face, flags=re.S)))


def has_budoux():
    try:
        import budoux  # noqa: F401
        return True
    except ImportError:
        return False


class Chart(unittest.TestCase):
    def setUp(self):
        self.types, self.m = build_tract.load_chart()
        self.at = {t['key']: i for i, t in enumerate(self.types)}

    def cell(self, a, d):
        return self.m[self.at[a]][self.at[d]]

    def test_shape_and_values(self):
        self.assertEqual(len(self.types), 18)
        self.assertEqual(sum(len(r) for r in self.m), 324)
        self.assertEqual({x for r in self.m for x in r}, {1.6, 1.0, 0.625, 0.390625})
        self.assertEqual([t['ja'] for t in self.types], JA)

    def test_game_multipliers(self):
        # Facts about the mobile game, kept as constants (no game data file in this repo): super effective 1.6,
        # not very effective 0.625, and 0.390625 where the main series has no effect.
        self.assertEqual(build_tract.GO, {200: 1.6, 100: 1.0, 50: 0.625, 0: 0.390625})
        self.assertEqual(0.625 * 0.625, 0.390625)
        self.assertFalse(os.path.exists(os.path.join(ROOT, 'data', 'tract', 'go_scalars.json')))

    def test_known_facts(self):
        self.assertEqual(self.cell('fire', 'grass'), 1.6)
        self.assertEqual(self.cell('water', 'fire'), 1.6)
        self.assertEqual(self.cell('fire', 'water'), 0.625)
        self.assertEqual(self.cell('normal', 'ghost'), 0.390625)
        self.assertEqual(self.cell('electric', 'ground'), 0.390625)
        self.assertEqual(self.cell('dragon', 'fairy'), 0.390625)
        self.assertEqual(self.cell('fairy', 'dragon'), 1.6)
        self.assertEqual(self.cell('normal', 'normal'), 1.0)

    def test_business_card_list_is_the_chart(self):
        for t, targets in build_tract.strong_against(self.types, self.m):
            self.assertEqual({x['key'] for x in targets}, {d for d in self.at if self.cell(t['key'], d) == 1.6})


class NoGameNames(unittest.TestCase):
    def test_card_backs(self):
        types, m = build_tract.load_chart()
        for lang in ('ja', 'en'):
            for face in (build_tract.back_meishi(lang, types, m), build_tract.back_hagaki(lang, types, m)):
                self.assertIsNone(BANNED.search(face), lang)

    def test_card_fronts_and_gospel_text(self):
        with open(build_tract.GOSPEL, encoding='utf8') as f:
            self.assertIsNone(BANNED.search(f.read()))
        if not has_budoux():
            self.skipTest('budoux is not installed (pip install budoux==0.7.0)')
        for size in build_tract.SIZES:
            for lang in ('ja', 'en'):
                self.assertIsNone(BANNED.search(build_tract.front(size, lang)), (size, lang))

    def test_disclaimer_on_every_back(self):
        types, m = build_tract.load_chart()
        for lang in ('ja', 'en'):
            for face in (build_tract.back_meishi(lang, types, m), build_tract.back_hagaki(lang, types, m)):
                self.assertIn('非公式・非売品', face)
                self.assertIn('Not affiliated with any game company', face)

    def test_page(self):
        with open(PAGE, encoding='utf8') as f:
            self.assertIsNone(BANNED.search(f.read()), PAGE)


@unittest.skipUnless(has_budoux(), 'budoux is not installed (pip install budoux==0.7.0)')
class Front(unittest.TestCase):
    def setUp(self):
        self.g = build_tract.gospel()
        self.layout = build_tract.chosen_layout()

    def test_approved_text(self):
        for lang, want in APPROVED.items():
            g = self.g[lang]
            self.assertEqual(g['steps'][3]['body'][-len(want['step4']):], want['step4'], lang)
            self.assertIn(want['prayer'], g['prayer'], lang)
            self.assertEqual(g['last'], want['last'], lang)
            self.assertEqual([st['ref_label'] for st in g['steps']], want['refs'], lang)

    def test_one_layout_for_both_languages(self):
        for size in build_tract.SIZES:
            self.assertEqual(self.layout[size]['ja'], self.layout[size]['en'], size)
            self.assertIn(self.layout[size]['ja'], build_tract.LAYOUTS[size], size)

    def test_card_prints_the_approved_text(self):
        for size in build_tract.SIZES:
            for lang in ('ja', 'en'):
                g, extras, t = self.g[lang], self.layout[size][lang], text(build_tract.front(size, lang))
                self.assertIn(g['title'], t)
                self.assertIn(g['last'], t)
                for i, st in enumerate(g['steps'], 1):
                    self.assertIn('%d. %s %s' % (i, st['heading'], st['ref_label']), t, (size, lang, i))
                    if size == 'hagaki':
                        self.assertIn(st['verse'], t, (size, lang, st['ref']))
                    if 'bodies' in extras or ('step4' in extras and i == 4):
                        self.assertIn(st['body'], t, (size, lang, i))
                if 'prayer' in extras:
                    self.assertIn(g['prayer'], t, (size, lang))
                if size == 'hagaki':
                    self.assertIn(g['bible'], t, (size, lang))
        self.assertTrue(any(APPROVED['ja']['step4'] in text(build_tract.front(s, 'ja')) or APPROVED['ja']['prayer'] in text(build_tract.front(s, 'ja'))
                            for s in build_tract.SIZES))

    def test_no_link_code_or_site_name(self):
        for size in build_tract.SIZES:
            for lang in ('ja', 'en'):
                face = build_tract.front(size, lang)
                for bad in ('http', 'github.io', '.org', '.com', 'www', 'QR', '<svg', '<img', 'Open Scripture', 'みことば工房'):
                    self.assertNotIn(bad, face, (size, lang, bad))

    def test_minimum_sizes(self):
        for size in build_tract.SIZES:
            for lang in ('ja', 'en'):
                sizes = [float(x) for x in re.findall(r'font-size:\s*([\d.]+)pt', build_tract.front(size, lang))]
                self.assertTrue(sizes)
                self.assertGreaterEqual(min(sizes), build_tract.MIN_PT[lang], (size, lang))

    def test_fits_on_the_card(self):
        try:
            build_tract.find_chrome()
        except StopIteration:
            self.skipTest('Chrome is not installed')
        font = build_tract.fonts()
        for size in build_tract.SIZES:
            for lang in ('ja', 'en'):
                ok, why = build_tract.fits(size, build_tract.front(size, lang), font)
                self.assertTrue(ok, (size, lang, why))

    def test_all_files_present(self):
        for s in build_tract.SIZES:
            for l in ('ja', 'en'):
                for end in ('.pdf', '-front.png', '-back.png'):
                    self.assertTrue(os.path.exists(os.path.join(CARDS, 'card-%s-%s%s' % (s, l, end))), (s, l, end))
        for gone in ('frontends/tract/qr-ja.svg', 'frontends/tract/qr-en.svg', 'frontends/home/good-news.html', 'scripts/tract_qr.js'):
            self.assertFalse(os.path.exists(os.path.join(ROOT, gone)), gone)
        with open(os.path.join(ROOT, 'links.json'), encoding='utf8') as f:
            self.assertFalse([x for x in json.load(f)['permanent'] if 'good-news' in x])

    def test_old_card_addresses_redirect(self):
        # cards printed from the 12-06 build carry codes for good-news/ and ja/good-news/; both send the reader to /tract/
        with open(os.path.join(ROOT, 'links.json'), encoding='utf8') as f:
            r = json.load(f)['redirects']
        self.assertEqual(r.get('good-news/'), 'tract/')
        self.assertEqual(r.get('ja/good-news/'), 'tract/?lang=ja')
        site = os.path.join(ROOT, 'site')
        if not os.path.exists(os.path.join(site, 'tract', 'index.html')):
            self.skipTest('site/ is not built')
        for old, to in (('good-news', '../tract/'), ('ja/good-news', '../../tract/?lang=ja')):
            with open(os.path.join(site, old, 'index.html'), encoding='utf8') as f:
                self.assertIn('location.replace("%s"' % to, f.read())


class Verses(unittest.TestCase):
    def setUp(self):
        self.g = build_tract.gospel()

    def test_japanese_checked_cards(self):
        with open(os.path.join(ROOT, 'frontends', 'workspace', 'cards.json'), encoding='utf8') as f:
            cards = {c['ref'].replace('Jhn', 'John'): ''.join(p['ja'] for p in c['pieces']) for c in json.load(f)['cards']}
        q = {st['ref']: st['verse'] for st in self.g['ja']['steps']}
        self.assertEqual(len(q), 4)
        for ref in ('John.3.16', 'Rom.6.23'):
            self.assertEqual(q[ref], cards[ref])

    def test_japanese_source(self):
        if not os.path.exists(KOUGO):
            self.skipTest('the Kougo-yaku file is not fetched (scripts/fetch_data.sh)')
        with open(KOUGO, encoding='utf8') as f:
            x = f.read()
        for st in self.g['ja']['steps']:
            src = re.search(r'<verse osisID="%s">(.*?)</verse>' % re.escape(st['ref']), x).group(1)
            self.assertEqual(st['verse'], re.sub(r'<[^>]+>', '', src), st['ref'])

    def test_english_source(self):
        if not os.path.exists(BSB):
            self.skipTest('BSB.json is not on this machine')
        with open(BSB, encoding='utf8') as f:
            books = {b['name']: b for b in json.load(f)['books']}
        name = {'John': 'John', 'Rom': 'Romans'}
        self.assertEqual(len(self.g['en']['steps']), 4)
        for st in self.g['en']['steps']:
            b, c, v = st['ref'].split('.')
            ch = next(x for x in books[name[b]]['chapters'] if x['chapter'] == int(c))
            self.assertEqual(st['verse'], next(x['text'] for x in ch['verses'] if x['verse'] == int(v)), st['ref'])


if __name__ == '__main__':
    unittest.main()
