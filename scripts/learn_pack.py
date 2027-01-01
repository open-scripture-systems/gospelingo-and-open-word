"""The data of the learning app (frontends/learn/index.html, built to /learn/) and of its verifier page (/learn/check/).

Nothing is typed here that exists elsewhere in the repo. The data is put together at build time from:

  the Gospel Japanese pack     frontends/gospel-japanese/lessons.json, through lesson_pack.with_cards (Speaking track)
  the Freedom Bible cards      frontends/learn/cards-jpnm.json (Reading and Translating tracks: the Japanese Bible of the app),
                               with the verse text read from the built Freedom Bible (frontends/workspace/data/t/jpnm)
  the verse cards              frontends/workspace/cards.json (the Kougo-yaku: off, see SHOW_KOUGO); the file is not changed
  the Translation Benchmark    bench/text/results/kougo.json (the two measures; a number that is missing is "not measured")
  Urdu, unless turned off      frontends/learn/urdu-unit1.json (a machine draft) and the built Urdu Bible text; see SHOW_URDU

Every lesson and every item carries a state: "draft", "review" or "checked". "checked" needs a mark in checked_by that is a
role with a number ("speaker 1", as lessons/README.md says). A personal name is not a mark: it says nothing about what
was checked, and it never leaves this file. The verse cards carry a name written into the file and no record of what was
checked (text, readings or meanings), so everything made from them is a draft: Reading and Translating are drafts. The
Freedom Bible cards were made by a computer and have an empty checked_by: every item made from them is a draft too.

    python3 scripts/learn_pack.py     print a count of what the data holds
"""
import hashlib, json, os, re, sys

import check_lessons  # WHO: what counts as a mark in checked_by (a role with a number, lessons/README.md)
import lesson_pack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'mts'))
import review_sets  # noqa: E402  the sets for readers of Japanese: screen text (ui) and the home-dialect drafts (nagoya, mikawa)
# The public name, approved by Kentaro on 2026-12-07; he accepts that it may have to change later. One word, capital G
# only. This is the one place the name is written, and the page lives at /learn/, so a change of name is one edit and
# moves no link.
NAME = 'Gospelingo'
NAME_JA = 'ゴスペリンゴ'
CHECK_CONF = os.path.join(ROOT, 'frontends', 'learn', 'check.json')
CARDS = os.path.join(ROOT, 'frontends', 'workspace', 'cards.json')
BENCH = os.path.join(ROOT, 'bench', 'text', 'results', 'kougo.json')
# The two measures are draft numbers about a named translation. The Lab page keeps its own behind a switch
# (bench_section.SHOW_BENCH_RESULTS), his earlier hold. False here too: the Translating screen then says in one line that
# the measures are not shown yet. The ows-meter component stays in the design gallery.
SHOW_MEASURES = False
# Urdu Reading unit 1 (John 3:16-17) is a machine draft that no Urdu reader has seen. Kentaro decided on 2026-12-07 to
# publish it, clearly labelled: every Urdu screen says it is a draft and that no Urdu reader has checked it. So it is on
# in a normal build, a plain make stage and make ship included. To build without it:
#
#     OWS_URDU=0 python3 scripts/build_site.py --draft        a build with no Urdu in the app
#     OWS_URDU=0 make stage, then OWS_URDU=0 OWS_SHIP=yes make ship        a release without it (stage and ship must agree)
#
# Off, the app shows Urdu as "Being prepared" and no Urdu data is in the page. The Urdu verse text is not in the repo: it
# is read from the built workspace data (frontends/workspace/data, made by scripts/build_workspace.py). Where that is
# missing, Urdu is left out with a message and the rest of the app is built as usual.
SHOW_URDU = os.environ.get('OWS_URDU') != '0'
URDU_UNIT = os.path.join(ROOT, 'frontends', 'learn', 'urdu-unit1.json')
WS_DATA = os.path.join(ROOT, 'frontends', 'workspace', 'data')
# The Japanese Bible of Reading and Translating: the Freedom Bible (フリーダム・バイブル, eBible.org jpnm, public domain), Kentaro's
# decision of 2026-12-08. Its cards (pieces, readings, romaji, meanings, notes) are a machine draft; the verse text is read
# from the built workspace data, never typed. Where that text is not built, the Freedom Bible is left out with a message.
JPNM_CARDS = os.path.join(ROOT, 'frontends', 'learn', 'cards-jpnm.json')
# The Kougo-yaku (口語訳) as a second choice. Off since 2026-12-08: the Japan Bible Society asked that readings shown with the
# 口語訳 match the ruby of the printed edition, and the readings of our 口語訳 cards are volunteer and machine data, not the
# paper ruby. Off, the 口語訳 is listed in onboarding as not selectable with the line KOUGO_OFF, none of its verses or items
# are in the app, and a learner whose saved choice was the 口語訳 is moved to the Freedom Bible. Its cards and this code
# path stay; to offer it again once the readings are checked against the printed edition, set this to True (one line).
SHOW_KOUGO = False
KOUGO_OFF = {'en': 'Kougo-yaku (1955): coming back once its readings are checked against the printed edition.',
             'ja': '口語訳（1955年）：読みがなを紙の版と照らし合わせたあとで、また使えるようにします。'}
# Courses whose Bible text is kept beside the unit (text-<id>.json): Spanish and Mandarin Chinese, each a machine draft until
# a native speaker has checked it. Since 2026-12-10 they use modern open Bibles: Spanish the Palabra de Dios para ti
# (text-spa-pdt.json, CC BY 4.0) and Chinese the Open Chinese Contemporary Bible of Biblica (text-cmn-ccb.json, CC BY-SA 4.0,
# simplified and traditional editions). The public-domain units before them stay as fallbacks, each with its own cuts:
# spanish-unit1-rv1909.json on the Reina-Valera 1909 (text-spa.json) and chinese-unit1-cuv1919.json on the Chinese Union
# Version of 1919 (text-cmn.json). To switch back, set OPEN_FALLBACK to True (one line); the credits on the sources page,
# NOTICE.md and SOURCES.md then need the same switch.
OPEN_FALLBACK = False
OPEN_UNITS = [os.path.join(ROOT, 'frontends', 'learn', n) for n in
              (('spanish-unit1-rv1909.json', 'chinese-unit1-cuv1919.json') if OPEN_FALLBACK else ('spanish-unit1.json', 'chinese-unit1.json'))]
OPEN_LICENCES = {'Public domain': None, 'CC BY 4.0': '/licenses/by/4.0/', 'CC BY-SA 4.0': '/licenses/by-sa/4.0/'}  # the deed's path at Creative Commons
OPEN_CHANGES = {'en': 'Shown here cut into pieces, with a say-it line.', 'ja': 'ここでは区切りに分け、発音の行を添えています。'}
SPEAKING_PACKS = {'es': os.path.join(ROOT, 'lessons', 'gospel-spanish', 'pack.json')}  # a course's Speaking lessons, where a lesson pack exists (a draft)
SAFETY = ('ur', 'zh')
# The source language of a course ("I speak"; LibreLingo's "For speakers of"): the language of its meanings, hints and feedback.
ENGLISH = {'code': 'en', 'name': {'en': 'English', 'ja': '英語', 'own': 'English'}}  # the verifier page shows the safety note above every way to send for these languages
URDU_STOP = chr(0x06D4)  # the Urdu full stop, taken off a word that ends its verse

# Reading, unit 1: the Gospel in four verses, in this order. "why" is the one line under the lesson name; "pray" is the
# one-line prayer prompt at the end of the lesson. Both are the app's own words, not Bible text.
READING = [
    ('Gen.1.1', {'en': 'God made everything.', 'ja': '神がすべてを造られた。'},
     {'en': 'Thank God, in your own words, that he made everything.', 'ja': 'すべてを造られた神に、自分の言葉で感謝しましょう。'}),
    ('Rom.6.23', {'en': 'Sin and the gift.', 'ja': '罪と賜物。'},
     {'en': 'Thank God for his gift: eternal life in Christ Jesus our Lord.', 'ja': '主キリスト・イエスにある永遠のいのちという賜物を、神に感謝しましょう。'}),
    ('Jhn.3.16', {'en': 'The Gospel in one verse.', 'ja': '一節にまとめられた福音。'},
     {'en': 'Pray for one Japanese person by name, that they would believe in the Son.', 'ja': '日本人のだれか一人の名前を挙げて、その人が御子を信じるように祈りましょう。'}),
    ('Mat.6.9', {'en': 'How to pray.', 'ja': '祈り方。'},
     {'en': 'Pray this verse to the Father, slowly, in Japanese.', 'ja': 'この聖句を、天の父に、日本語でゆっくり祈りましょう。'}),
]
# Reading, unit 2: the Lord's Prayer, the verses after Matthew 6:9 (Freedom Bible only: the cards are in cards-jpnm.json).
# The names of these verses are written here, since the Gospel Japanese pack names only the four verses of unit 1.
READING2 = [
    ('Mat.6.10', {'en': 'Your kingdom, Your will.', 'ja': '御国と御心。'},
     {'en': 'Ask in your own words for God\'s will to be done in Japan.', 'ja': '日本で神の御心が行われるように、自分の言葉で祈りましょう。'}),
    ('Mat.6.11', {'en': 'What we need today.', 'ja': '今日必要なもの。'},
     {'en': 'Thank God for what He gave you today, and ask for tomorrow\'s needs.', 'ja': '今日与えられたものを神に感謝し、明日に必要なものを求めましょう。'}),
    ('Mat.6.12', {'en': 'Forgiven and forgiving.', 'ja': '赦され、赦す。'},
     {'en': 'Bring to God someone you need to forgive.', 'ja': '赦す必要のある人のことを神の前に持って行きましょう。'}),
    ('Mat.6.13', {'en': 'Kept from the evil one.', 'ja': '悪い者から守られる。'},
     {'en': 'Pray the whole Lord\'s Prayer in Japanese, slowly.', 'ja': '主の祈りの全体を、日本語でゆっくり祈りましょう。'}),
]
# Reading, unit 3: John 1:1 to 5, the Word (Freedom Bible only).
READING3 = [
    ('Jhn.1.1', {'en': 'The Word was God.', 'ja': '言葉は神であった。'},
     {'en': 'Thank Jesus, the Word, that He came to make God known.', 'ja': '言葉であるイエスが神を知らせるために来られたことを感謝しましょう。'}),
    ('Jhn.1.2', {'en': 'With God in the beginning.', 'ja': '初めに神とともに。'},
     {'en': 'Praise Jesus, who was with the Father before anything was made.', 'ja': '何かが造られる前から父とともにおられたイエスを賛美しましょう。'}),
    ('Jhn.1.3', {'en': 'All things through Him.', 'ja': 'すべてはこの方を通して。'},
     {'en': 'Thank God for one thing He made that you saw today.', 'ja': '今日見た、神が造られたものを一つ挙げて感謝しましょう。'}),
    ('Jhn.1.4', {'en': 'Life and light.', 'ja': '命と光。'},
     {'en': 'Pray for one Japanese person to see the light of Jesus.', 'ja': '日本人のだれか一人が、イエスの光を見るように祈りましょう。'}),
    ('Jhn.1.5', {'en': 'The light shines.', 'ja': '光は輝いている。'},
     {'en': 'Pray this verse, in Japanese, over a dark place you know.', 'ja': '知っている暗い場所のために、この聖句を日本語で祈りましょう。'}),
]
# Reading, unit 4: Psalm 23:1 to 4, the Lord is my shepherd (Freedom Bible only).
READING4 = [
    ('Psa.23.1', {'en': 'The Lord is my shepherd.', 'ja': '主は私の羊飼い。'},
     {'en': 'Tell God one thing you need, and thank Him that He cares for you.', 'ja': '必要なものを一つ神に伝え、心にかけてくださることを感謝しましょう。'}),
    ('Psa.23.2', {'en': 'Rest and quiet water.', 'ja': '休みと穏やかな水。'},
     {'en': 'Ask God to give rest to someone who is tired.', 'ja': '疲れているだれかに神が休みを与えてくださるように祈りましょう。'}),
    ('Psa.23.3', {'en': 'A soul restored.', 'ja': '魂を生き返らせる。'},
     {'en': 'Pray that a Japanese friend would be made alive in Christ.', 'ja': '日本人の友だちが、キリストにあって生かされるように祈りましょう。'}),
    ('Psa.23.4', {'en': 'You are with me.', 'ja': 'あなたが共におられる。'},
     {'en': 'Pray for someone who is afraid, that they would know God is with them.', 'ja': '恐れているだれかが、神が共におられることを知るように祈りましょう。'}),
]
# Reading, unit 5: Matthew 28:18 to 20, the Great Commission (Freedom Bible only).
READING5 = [
    ('Mat.28.18', {'en': 'All authority is His.', 'ja': 'すべての権威はこの方に。'},
     {'en': 'Pray that people in Japan would come under the loving rule of Jesus.', 'ja': '日本の人々が、イエスの愛による支配のもとに来るように祈りましょう。'}),
    ('Mat.28.19', {'en': 'Go and make disciples.', 'ja': '行って、弟子としなさい。'},
     {'en': 'Ask God to send workers to Japan, and ask Him where He is sending you.', 'ja': '日本に働き手を送ってくださるように、また自分をどこに遣わされるのかを、神に祈りましょう。'}),
    ('Mat.28.20', {'en': 'I am with you always.', 'ja': 'いつも共にいる。'},
     {'en': 'Thank Jesus that He is with you as you learn Japanese for His sake.', 'ja': 'イエスのために日本語を学ぶあなたと、イエスが共にいてくださることを感謝しましょう。'}),
]
UNIT_REFS = {'Mat.6.10': {'en': 'Matthew 6:10', 'ja': 'マタイによる福音書 6:10'}, 'Mat.6.11': {'en': 'Matthew 6:11', 'ja': 'マタイによる福音書 6:11'},
             'Mat.6.12': {'en': 'Matthew 6:12', 'ja': 'マタイによる福音書 6:12'}, 'Mat.6.13': {'en': 'Matthew 6:13', 'ja': 'マタイによる福音書 6:13'}}
UNIT_REFS.update({'Jhn.1.%d' % n: {'en': 'John 1:%d' % n, 'ja': 'ヨハネによる福音書 1:%d' % n} for n in range(1, 6)})
UNIT_REFS.update({'Psa.23.%d' % n: {'en': 'Psalm 23:%d' % n, 'ja': '詩篇 23:%d' % n} for n in range(1, 5)})
UNIT_REFS.update({'Mat.28.%d' % n: {'en': 'Matthew 28:%d' % n, 'ja': 'マタイによる福音書 28:%d' % n} for n in range(18, 21)})
# Conversations: the friend's line, then the learner's reply. Only phrases that are already in the pack, by id, so no new
# Japanese is written here. Which lines answer which was arranged for this app and has not been checked by a person.
CONVERSATIONS = [
    {'id': 'meeting', 'lesson': 'hello', 'title': {'en': 'Meeting someone', 'ja': 'はじめて会う'},
     'turns': [['friend', 'konnichiwa'], ['you', 'konnichiwa'], ['friend', 'hajimemashite'], ['you', 'hajimemashite'],
               ['friend', 'onamae'], ['you', 'watashi-wa'], ['friend', 'yoroshiku'], ['you', 'yoroshiku']],
     'wrong': ['ten-no', 'kamisama-dare', 'maishuu']},  # 'mata' and 'arigatou' can also be said after 'yoroshiku'; what we believe ('kami-no-ko', 'yomigaeri') is never marked "Not this one"
    {'id': 'who-is-god', 'lesson': 'questions', 'title': {'en': 'Who is God? Who is Jesus?', 'ja': '神さまはだれ？ イエスさまはだれ？'},
     'turns': [['friend', 'kamisama-dare'], ['you', 'tsukutta-kata'], ['friend', 'iesu-dare'], ['you', 'kami-no-ko']],
     'wrong': ['konnichiwa', 'amerika-kara', 'hajimemashite', 'maishuu']},
]
# Open-licence Japanese Bibles (SOURCES.md), in the order onboarding lists them. A lesson needs verse cards (word helps).
# "ready" is worked out by build(): the Freedom Bible when its text is built, the Kougo-yaku when SHOW_KOUGO is on.
BIBLES = [
    {'id': 'jpnm', 'name': {'en': 'フリーダム・バイブル Freedom Bible', 'ja': 'フリーダム・バイブル'}, 'year': '', 'ready': True,
     'note': {'en': 'Freedom Bible (フリーダム・バイブル): a modern Japanese translation in the public domain, still being revised by its translator.',
              'ja': 'フリーダム・バイブル：パブリックドメインの現代日本語訳で、翻訳者がいまも改訂を続けています。'}},
    {'id': 'kougo', 'name': {'en': '口語訳 Kougo-yaku', 'ja': '口語訳'}, 'year': '1954/1955', 'ready': True,
     'note': {'en': 'With word helps.', 'ja': 'ことばの手引きがあります。'}},
    {'id': 'bungo', 'name': {'en': '文語訳 Bungo-yaku', 'ja': '文語訳'}, 'year': '1917', 'ready': False,
     'note': {'en': 'Word helps not made yet.', 'ja': 'ことばの手引きがまだありません。'}},
]
KANJI = '㐀-鿿々〆'
PUNCT = '、。，．・「」『』？！?!,. 　'


def state(mark, pack_status='draft'):
    """The state of one item from its checked_by mark. Only a role with a number counts ("speaker 1"); a personal name or any
    other text counts as no mark. Only the word leaves; the mark itself does not."""
    if isinstance(mark, str) and check_lessons.WHO.match(mark.strip()):
        return 'checked'
    return 'review' if pack_status in ('review', 'in review') else 'draft'


def hira(s):
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)


def ruby(text, reading):
    """Furigana for a text from its reading: [[base, reading above it or ''], ...]. The kana in the text hold the reading in
    place, so 愛して下さった with あいしてくださった gives 愛 (あい), して, 下 (くだ), さった. None when the text has no kanji, has no
    reading, or the two do not fit (the page then shows the reading on a line of its own)."""
    if not reading or not re.search('[%s]' % KANJI, text):
        return None
    segs = re.findall('[%s]+|[^%s]+' % (KANJI, KANJI), text)
    kanji = lambda seg: re.match('[%s]' % KANJI, seg)
    bare = lambda x: ''.join(c for c in x if c not in PUNCT)
    m = re.match('^' + ''.join('([^%s]+?)' % re.escape(PUNCT) if kanji(seg) else re.escape(hira(seg)) for seg in segs) + '$', hira(reading))  # the marks hold the reading in place too
    if not m:
        if any(not kanji(seg) and not bare(seg) for seg in segs[1:-1]):
            return None  # 毎週、教会 with a reading that has no mark: nothing says where one word ends (it was 毎[ま], 教会[いしゅうきょうかい])
        m = re.match('^' + ''.join('(.+?)' if kanji(seg) else re.escape(hira(bare(seg))) for seg in segs) + '$', hira(bare(reading)))
    if not m:
        return None
    got, out = iter(m.groups()), []
    for seg in segs:
        out.append([seg, next(got)] if re.match('[%s]' % KANJI, seg) else [seg, ''])
    return out


def dig(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def measures(path=BENCH):
    """The two measures of section 8 of the design: natural, and preserves the original. Never one score. Each row is a plain
    name and the measured value as text, or None when the benchmark has no number (shown as "not measured")."""
    r = {}
    if SHOW_MEASURES and os.path.exists(path):
        with open(path, encoding='utf8') as f:
            r = json.load(f)
    num = lambda v, fmt: None if v is None else {'en': fmt % v, 'ja': fmt % v}
    pct = lambda v: None if v is None else {'en': '%s%%' % ('%.1f' % (100 * v)).rstrip('0').rstrip('.'), 'ja': '%s%%' % ('%.1f' % (100 * v)).rstrip('0').rstrip('.')}
    sample = dig(r, 'dimensions', 'readability', 'sample', 'all') or {}
    kept, checked = dig(r, 'dimensions', 'original_context', 'context_markers', 'kept'), dig(r, 'dimensions', 'original_context', 'context_markers', 'checked')
    creeds, cross = dig(r, 'dimensions', 'possible_heresy', 'creeds') or {}, dig(r, 'dimensions', 'possible_heresy', 'offense_of_the_cross') or {}
    items, answered = (creeds.get('items') or 0) + (cross.get('items') or 0), (creeds.get('answered') or 0) + (cross.get('answered') or 0)
    rated = None if not items else {'en': '%d of %d rated by people' % (answered, items), 'ja': '%d 件中 %d 件を人が評価' % (items, answered)}
    return {
        'shown': bool(r), 'text': dig(r, 'name'), 'run_date': dig(r, 'run_date'),
        'natural': [
            {'name': {'en': 'Characters a sentence', 'ja': '一文あたりの文字数'}, 'value': num(sample.get('chars_per_sentence'), '%.1f')},
            {'name': {'en': 'Kanji outside the school list', 'ja': '常用漢字表にない漢字'}, 'value': pct(sample.get('non_joyo_kanji_share'))},
            {'name': {'en': 'Classical forms in 100 sentences', 'ja': '100文あたりの文語の形'}, 'value': num(sample.get('classical_markers_per_100_sentences'), '%.1f')},
        ],
        'preserves': [
            {'name': {'en': 'Greek words with a link', 'ja': '対応づけのあるギリシア語の語'}, 'value': pct(dig(r, 'dimensions', 'faithfulness', 'alignment_coverage', 'share'))},
            {'name': {'en': 'Context markers kept', 'ja': '保たれた文脈のしるし'},
             'value': None if kept is None or not checked else {'en': '%d of %d' % (kept, checked), 'ja': '%d 件中 %d 件' % (checked, kept)}},
            {'name': {'en': 'Creed and cross checks', 'ja': '信条と十字架についての確認'}, 'value': rated},
        ],
    }


def urdu_course(data=WS_DATA, unit=URDU_UNIT):
    """Urdu Reading unit 1 as the app needs it, or None (with a message) when the built Urdu text is not there.

    Every Urdu word of the verses comes from the built text of the Biblica Open Urdu Contemporary Version (t/urd), by its
    place in the verse: the unit file gives numbers and never the words. The credit and the licence come from the
    workspace manifest, as scripts/build_workspace.py wrote them. Everything else (pieces, meanings, the Roman line, the
    notes on the script) is the unit file's machine draft, and every item carries its state, "draft"."""
    U = lesson_pack.load(unit)
    man, st = os.path.join(data, 'manifest.json'), U['state']
    if not os.path.exists(man) or not os.path.exists(os.path.join(data, 't', U['text'], 'Jhn', '3.json')):
        print('learn_pack: the built Urdu text is not in %s. Urdu is left out of this build. '
              'Run scripts/build_workspace.py first (it needs data/raw/urdoucv, see scripts/fetch_data.sh).' % os.path.relpath(data, ROOT), file=sys.stderr)
        return None
    m = lesson_pack.load(man)
    src = next(x for x in m['sources'] if x['id'] == U['source'])
    note = m['texts'][U['text']]['note']
    short = {'en': note['en'].split(' Footnotes')[0], 'ja': note['ja'].split('脚注')[0]}  # the name, the copyright line and the licence
    licence = src['license'].split(':')[0]
    assert all(licence in short[k] and 'Biblica' in short[k] for k in short) and licence.startswith('CC BY-SA'), short
    assert st == 'draft', 'the Urdu unit is a machine draft until a person who reads Urdu has checked it'

    def text_of(ref):
        book, ch, n = ref.split('.')
        return ''.join(seg[0] for seg in lesson_pack.load(os.path.join(data, 't', U['text'], book, ch + '.json'))['v'][n])
    return script_course(U, text_of, short, src['credit'], licence, src['license_url'])


PUNCT_END = URDU_STOP + ',.;:!?' + chr(0xFF0C) + chr(0x3002) + chr(0xFF1B) + chr(0xFF1A) + chr(0xFF01) + chr(0xFF1F) + chr(0x3001) + chr(0x300D) + chr(0x300F) + chr(0x201D) + chr(0x2019) + '"' + ')'
PUNCT_START = chr(0xBF) + chr(0xA1) + chr(0x300C) + chr(0x300E) + chr(0x201C) + chr(0x2018) + '"' + '('
HAN = re.compile('[%s-%s%s-%s]' % (chr(0x4E00), chr(0x9FFF), chr(0x3400), chr(0x4DBF)))


def tokens_of(text, mode):
    """The tokens of a verse and what joins them. 'words': the runs between spaces, joined by a space (Urdu, Spanish).
    'chars': one Chinese character each, with every mark and space after it kept on it, and an opening mark kept on the
    character it opens (so there are as many tokens as characters), joined by nothing."""
    if mode != 'chars':
        return text.split(' '), ' '
    out, lead = [], ''
    for c in text:
        if HAN.match(c):
            out.append(lead + c); lead = ''
        elif c in PUNCT_START or lead or not out:
            lead += c
        else:
            out[-1] += c
    assert not lead and ''.join(out) == text, text
    return out, ''


def script_course(U, text_of, short, full, licence, licence_url, alt_of=None):
    """A Reading course in a language with its own script or spelling, from its unit file (the shape of
    frontends/learn/urdu-unit1.json): every word of a verse is taken from the Bible text by its place in the verse, and the
    unit file gives numbers, meanings and the Roman or say-it line, never the words. Everything in it is a machine draft,
    and every item carries its state, "draft". The ids carry the language code."""
    st = U['state']
    assert st == 'draft', 'a course is a machine draft until a person who reads the language has checked it'
    lang, name = U['language'], U['language']['name']
    code, mode = lang['code'], U.get('tokens', 'words')

    verses, tokens, items = [], {}, []
    for V in U['verses']:
        text = text_of(V['ref'])
        (words, join), roman = tokens_of(text, mode), V['roman'].split(' ')
        alt = tokens_of(alt_of(V['ref']), mode)[0] if alt_of else None  # the same verse in another script (traditional Chinese), token for token
        assert alt is None or len(alt) == len(words), (V['ref'], len(alt), len(words))
        assert len(words) == len(roman), (V['ref'], len(words), len(roman))  # one Roman word for each word of the verse
        assert sum(k for k, _ in V['pieces']) == len(words), V['ref']
        tokens[V['ref']] = (words, roman, join, alt)
        pieces, at = [], 0
        for i, (k, meaning) in enumerate(V['pieces']):
            pieces.append({'id': 'piece:%s:%s:%d' % (code, V['ref'], i + 1), 'text': join.join(words[at:at + k]), 'alt': join.join(alt[at:at + k]) if alt else None, 'reading': '', 'pronunciation': ' '.join(roman[at:at + k]),
                           'meaning': meaning, 'from': at, 'to': at + k, 'state': st})
            at += k
        assert join.join(p['text'] for p in pieces) == text, V['ref']  # the pieces are the verse, exactly
        verses.append({'id': 'verse:%s:%s' % (code, V['ref']), 'ref': V['ref'], 'reference': V['reference'], 'text': text,
                       'alt': join.join(alt) if alt else None, 'tokens': [dict({'t': w, 'r': r}, **({'a': alt[i]} if alt else {})) for i, (w, r) in enumerate(zip(words, roman))], 'pieces': pieces, 'state': st})
        where = {'en': '%s, Reading: %s' % (name['en'], V['reference']['en']), 'ja': '%s・読む：%s' % (name['ja'], V['reference']['ja'])}
        items.append({'id': 'verse:%s:%s' % (code, V['ref']), 'kind': 'verse', 'lang': lang['code'], 'where': where, 'text': text, 'reading': '', 'pronunciation': V['roman'],
                      'meaning': ' '.join(p['meaning'] for p in pieces), 'state': st})
        items += [{'id': p['id'], 'kind': 'piece', 'lang': lang['code'], 'where': where, 'text': p['text'], 'reading': '', 'pronunciation': p['pronunciation'],
                   'meaning': p['meaning'], 'state': st} for p in pieces]

    def span(at):  # the words of a verse from the first number to the last, counted from 1, without the full stop
        ref, a, b = at
        words, roman, join, alt = tokens[ref]
        assert 1 <= a <= b <= len(words), at
        clean = lambda ws: join.join(ws[a - 1:b]).rstrip(PUNCT_END + ' ' + chr(0x3000)).lstrip(PUNCT_START + chr(0x3000))
        return clean(words), ' '.join(roman[a - 1:b]), (clean(alt) if alt else None)

    words = {}
    for W in U['words']:
        text, roman, alt = span(W['at'])
        words[W['id']] = {'id': code + ':' + W['id'], 'text': text, 'alt': alt, 'reading': '', 'pronunciation': roman, 'meaning': W['meaning'], 'ref': W['at'][0], 'from': W['at'][1] - 1,
                          'to': W['at'][2], 'avoid': [code + ':' + x for x in W.get('avoid', [])], 'state': st}
    assert len({w['meaning'] for w in words.values()}) == len(words)  # no two words share a meaning, so every choice has one answer

    lessons, used = [], set()
    for n, L in enumerate(U['lessons'], 1):
        assert L['verse'] in tokens and all(w in words for w in L['words']), L['id']
        card = None
        if L.get('script'):
            sc = L['script']
            ex = lambda at: dict(zip(('text', 'pronunciation', 'alt'), span(at)))
            # each letter in the other script too, read off the verses where both scripts stand token for token
            altc = {HAN.findall(t)[0]: HAN.findall(a)[0] for ws, _, _, al in tokens.values() if al for t, a in zip(ws, al) if HAN.findall(t) and HAN.findall(a)}
            card = {'id': 'script:' + L['id'], 'points': sc['points'], 'letters': [dict(c, alt=altc.get(c['letter'])) if altc else c for c in sc['letters']],
                    'marks': [dict({k: v for k, v in mk.items() if k != 'example'}, example=ex(mk['example'])) for mk in sc['marks']],
                    'example': ex(sc['example']) if sc.get('example') else None, 'state': st}
        lessons.append({'id': L['id'], 'n': n, 'ref': L['verse'], 'title': L['title'], 'why': L['why'], 'words': [code + ':' + w for w in L['words']], 'do': L['do'],
                        'pieces': L.get('pieces', []), 'script': card, 'pray': L.get('pray'), 'state': st})
        where = {'en': '%s, Reading R%d: %s' % (name['en'], n, L['title']['en']), 'ja': '%s・読む R%d：%s' % (name['ja'], n, L['title']['ja'])}
        for w in L['words']:
            assert w not in used, w  # a word is met in one lesson
            used.add(w)
            x = words[w]
            items.append({'id': 'word:' + x['id'], 'kind': 'word', 'lang': lang['code'], 'where': where, 'text': x['text'], 'reading': '', 'pronunciation': x['pronunciation'],
                          'meaning': x['meaning'], 'state': st})
        if card:
            rows = ['%s %s: %s' % (c['letter'], c['name'], c['sound']['en']) for c in card['letters']] + ['%s: %s' % (c['name'], c['sound']['en']) for c in card['marks']]
            items.append({'id': card['id'], 'kind': 'script', 'lang': lang['code'], 'where': where, 'text': ' '.join(c['letter'] for c in card['letters']), 'reading': '',
                          'pronunciation': ' '.join(c['name'] for c in card['letters']), 'meaning': ' '.join(p['en'] for p in card['points']) + ' ' + '; '.join(rows), 'state': st})
    assert used == set(words), set(words) - used
    b = U['bible']
    return {
        'language': {k: lang[k] for k in ('code', 'name', 'listener', 'direction', 'speech')}, 'for': U.get('for', ENGLISH), 'state': st,
        'check_language': U.get('check_language') or {k: lang[k] for k in ('code', 'name')},
        'bible': {'version': b['version'], 'credit': short, 'full': full, 'licence': licence, 'licence_url': licence_url, 'changes': b['changes']},
        'bibles': [{'id': b['id'], 'name': {'en': b['version'], 'ja': b['version']}, 'year': b['year'], 'ready': True, 'note': b['note']}], 'bible_note': b['others'],
        'roman': U.get('roman') or {'name': {'en': 'say-it', 'ja': '発音の目安'}, 'note': U['pron_note'], 'rules': []}, 'join': tokens_of('', 'words')[1] if mode != 'chars' else '',
        'draft_note': None,  # no made-by-AI or not-checked notes on any screen (Kentaro, 2026-12-10)
        'safety': code in SAFETY, 'scripts': U['scripts'], 'unit': U['unit'], 'verses': verses, 'words': [words[w['id']] for w in U['words']], 'reading': lessons, 'items': items, 'speaking': [],
    }



def open_course(unit, text=None):
    """A course whose Bible text is a small file in this folder (text-<id>.json): only the verses of its lessons, with where
    they came from, the licence and what was changed. Since 2026-12-10: the Palabra de Dios para ti (eBible.org, CC BY 4.0)
    for Spanish and the Open Chinese Contemporary Bible (eBible.org, CC BY-SA 4.0, a simplified and a traditional edition)
    for Chinese; the public-domain fallbacks are the Reina-Valera 1909 (eBible.org) and the 1919 Chinese Union Version
    (Wikisource). None when a file is missing."""
    if not os.path.exists(unit):
        return None
    U = lesson_pack.load(unit)
    text = text or os.path.join(os.path.dirname(unit), 'text-%s.json' % U['text'])
    if not os.path.exists(text):
        print('learn_pack: %s is missing, so %s is left out of this build.' % (os.path.relpath(text, ROOT), U['language']['name']['en']), file=sys.stderr)
        return None
    X = lesson_pack.load(text)
    assert X['licence'] in OPEN_LICENCES and X['source_url'].split('/')[2] in ('ebible.org', 'zh.wikisource.org') and U['source'] in (X.get('ebible_id'), X.get('source_id')), unit
    U['bible'].setdefault('changes', OPEN_CHANGES)
    if X['licence'] == 'Public domain':
        short = {'en': X['credit']['en'].replace(', public domain', ''), 'ja': X['credit']['ja'].replace('、パブリックドメイン', '')}  # the licence is the link beside it
        url = '../sources/'
    else:  # an open licence: the short credit from the file, the licence linked to its deed, the copyright notice in full
        short, url = X['short'], X['licence_url']
        assert url.split('/')[2] == 'creativecommons.org' and url.endswith(OPEN_LICENCES[X['licence']]) and X['copyright_url'].split('/')[2] == 'ebible.org', text
        if 'Biblica, Inc.' in X['credit']['en']:  # Biblica's terms: name it, list the changes, the original-work line, the same licence
            assert X['licence'].startswith('CC BY-SA') and all('Biblica' in short[k] for k in short), text
            assert X['attribution'] in X['credit']['en'] and all(X['attribution'] in U['bible']['changes'][k] for k in ('en', 'ja')), text
    trad = (X.get('traditional') or {}).get('verses') if any(sc['id'] == 'hant' for sc in U['scripts']) else None
    return script_course(U, lambda ref: X['verses'][ref], short, X['credit'], X['licence'], url, alt_of=(lambda ref: trad[ref]) if trad else None)


# English for Japanese speakers (Kentaro, 2026-12-10: "Learn English from Japanese in the Gospel"): the Japanese course's
# card shape turned around. English verses from the Berean Standard Bible (text-eng.json, public domain), cut into pieces
# with Japanese meanings (cards-eng-*.json, a machine draft), the Freedom Bible verse beside each for the whole meaning,
# the same units, and the Gospel Japanese conversation mirrored (lessons/gospel-english-ja/pack.json).
EN_CARDS = [os.path.join(ROOT, 'frontends', 'learn', n) for n in ('cards-eng-1.json', 'cards-eng-2.json')]
EN_PACK = os.path.join(ROOT, 'lessons', 'gospel-english-ja', 'pack.json')
JAPANESE = {'code': 'ja', 'name': {'en': 'Japanese', 'ja': '日本語', 'own': '日本語'}}
EN_UNITS = [  # (unit, its title, the verses)
    (1, {'en': 'The Gospel in five verses', 'ja': '五つの聖句で知る福音'}, ['Gen.1.1', 'Rom.6.23', 'Jhn.3.16', 'Jhn.3.17', 'Mat.6.9']),
    (2, {'en': "The Lord's Prayer", 'ja': '主の祈り'}, ['Mat.6.10', 'Mat.6.11', 'Mat.6.12', 'Mat.6.13']),
    (3, {'en': 'In the beginning was the Word', 'ja': '初めに言葉があった'}, ['Jhn.1.%d' % n for n in range(1, 6)]),
    (4, {'en': 'The Lord is my shepherd', 'ja': '主は私の羊飼い'}, ['Psa.23.%d' % n for n in range(1, 5)]),
    (5, {'en': 'Go and make disciples', 'ja': '行って弟子としなさい'}, ['Mat.28.%d' % n for n in range(18, 21)]),
]
EN_JHN317 = ({'en': 'Sent to save.', 'ja': '救うために遣わされた。'},
             {'en': 'Thank God that He sent His Son to save, not to condemn.', 'ja': '罪に定めるためではなく、救うために御子を遣わされた神に感謝しましょう。'})


def english_lines(t):
    """A why or pray line of the Japanese course, said for a learner of English."""
    return {'en': t['en'].replace('in Japanese', 'in English').replace('learn Japanese', 'learn English'),
            'ja': t['ja'].replace('日本語で', '英語で').replace('日本語を学ぶ', '英語を学ぶ')}


def english_course(data=None):
    """English for Japanese speakers, as a card course (see EN_UNITS), or None when a file is missing."""
    data = data or WS_DATA
    text = os.path.join(ROOT, 'frontends', 'learn', 'text-eng.json')
    if not all(os.path.exists(p) for p in EN_CARDS + [text]):
        return None
    X = lesson_pack.load(text)
    assert X['licence'] == 'Public domain' and X['source_id'] == 'bsb', text
    cards = {c['ref']: c for p in EN_CARDS for c in lesson_pack.load(p)['cards']}
    lines = {r: (why, pray) for r, why, pray in READING + READING2 + READING3 + READING4 + READING5}
    lines['Jhn.3.17'] = EN_JHN317
    refs = dict(UNIT_REFS, **{v['ref']: v['reference'] for v in lesson_pack.load(lesson_pack.JAPANESE)['verses']})
    refs['Jhn.3.17'] = {'en': 'John 3:17', 'ja': 'ヨハネによる福音書 3:17'}
    verses, reading, items = [], [], []
    for unit, _title, rs in EN_UNITS:
        for ref in rs:
            c, text_ = cards[ref], X['verses'][ref]
            assert ' '.join(p['text'] for p in c['pieces']) == text_, '%s: the pieces of the English card are not the verse' % ref
            st = 'open'  # Kentaro, 2026-12-10: Japanese in the app is not a draft (only the dialects are); open to correction
            book, ch, n = ref.split('.')
            jp = os.path.join(data, 't', 'jpnm', book, ch + '.json')  # the whole verse in Japanese: the Freedom Bible (public domain)
            line = ''.join(seg[0] for seg in lesson_pack.load(jp)['v'][n]) if os.path.exists(jp) else None
            pieces = [{'id': 'piece:en:%s:%d' % (ref, i + 1), 'text': p['text'], 'reading': '', 'pronunciation': '', 'meaning': p['meaning'], 'ruby': None, 'state': st}
                      for i, p in enumerate(c['pieces'])]
            words = [{'id': 'en:%s:%s' % (ref, w['text']), 'text': w['text'], 'reading': '', 'pronunciation': '', 'meaning': w['meaning'], 'ruby': None, 'state': st} for w in c['words']]
            verses.append({'id': 'verse:en:' + ref, 'ref': ref, 'reference': refs[ref], 'text': text_, 'pieces': pieces, 'words': words, 'note': c.get('note'), 'state': st,
                           'line': {'text': line, 'lang': 'ja', 'credit': {'en': 'Freedom Bible', 'ja': 'フリーダム・バイブル'}} if line else None})
            why, pray = lines[ref]
            reading.append({'id': 'read-en-' + ref, 'ref': ref, 'why': english_lines(why), 'pray': english_lines(pray), 'state': st, 'unit': unit})
            where = {'en': 'English, Reading: ' + refs[ref]['en'], 'ja': '英語・読む：' + refs[ref]['ja']}
            items.append({'id': 'verse:en:' + ref, 'kind': 'verse', 'lang': 'en', 'where': where, 'text': text_, 'reading': '', 'pronunciation': '',
                          'meaning': ' '.join(p['meaning'] for p in pieces), 'state': st})
            items += [{'id': p['id'], 'kind': 'piece', 'lang': 'en', 'where': where, 'text': p['text'], 'reading': '', 'pronunciation': '', 'meaning': p['meaning'], 'state': st} for p in pieces]
            items += [{'id': 'word:' + w['id'], 'kind': 'word', 'lang': 'en', 'where': where, 'text': w['text'], 'reading': '', 'pronunciation': '', 'meaning': w['meaning'], 'state': st} for w in words]
    seen = [w['text'] for v in verses for w in v['words']]
    assert len(seen) == len(set(seen)), 'a word is taught twice'
    lang = {'code': 'en', 'name': {'en': 'English', 'ja': '英語', 'own': 'English'}, 'listener': {'en': 'an English speaker', 'ja': '英語を話す人'}, 'direction': 'ltr', 'speech': 'en-US'}
    speaking, conversations = [], []
    if os.path.exists(EN_PACK):
        pk = lesson_pack.load(EN_PACK)
        assert pk.get('meaning_language') == 'ja' and pk['language']['code'] == 'en', EN_PACK
        speaking, more = pack_speaking(lang, pk)
        for x in [L for L in speaking] + [ph for L in speaking for ph in L['phrases']] + more:  # Japanese is not a draft: open to correction
            if x.get('state') in ('draft', 'review'):
                x['state'] = 'open'
        items += more
        by_lesson = {L['id']: S['id'] for L, S in zip(pk['lessons'], speaking)}
        for cv in CONVERSATIONS:  # the Gospel Japanese conversations, by phrase id, turned around
            if cv['lesson'] in by_lesson:
                conversations.append(dict(cv, id='en-' + cv['id'], lesson=by_lesson[cv['lesson']], state='open', turns=[[who, 'en:' + pid] for who, pid in cv['turns']], wrong=['en:' + pid for pid in cv['wrong']]))
    return {
        'kind': 'cards', 'language': lang, 'for': JAPANESE, 'check_language': JAPANESE, 'state': 'open', 'join': ' ',
        'bible': {'version': 'Berean Standard Bible', 'credit': {'en': 'Berean Standard Bible', 'ja': 'Berean Standard Bible'}, 'full': X['credit'], 'licence': X['licence'],
                  'licence_url': '../sources/', 'changes': {'en': 'Shown here cut into pieces, with Japanese meanings and notes; the Freedom Bible (public domain) is shown beside each verse.',
                                                           'ja': 'ここでは区切りに分け、日本語の意味と説明を添えています。各節の横にフリーダム・バイブル（パブリックドメイン）を表示しています。'}},
        'bibles': [{'id': 'bsb', 'name': {'en': 'Berean Standard Bible', 'ja': 'Berean Standard Bible'}, 'year': '2023', 'ready': True,
                    'note': {'en': 'A modern English translation in the public domain.', 'ja': 'パブリックドメインの現代英語訳です。'}}],
        'bible_note': {'en': 'English verses from the Berean Standard Bible, public domain.', 'ja': '英語の聖句は Berean Standard Bible（パブリックドメイン）です。'},
        'roman': None, 'scripts': [{'id': 'latin', 'name': {'en': 'English', 'ja': '英語'}, 'note': {'en': 'English, as it is written.', 'ja': '英語をそのまま読みます。'}}],
        'unit_titles': {str(u): t for u, t, _ in EN_UNITS},
        'draft_note': None,
        'safety': False, 'unit': EN_UNITS[0][1], 'verses': verses, 'words': [], 'reading': reading, 'speaking': speaking, 'conversations': conversations, 'items': items,
    }


def courses(urdu=None):
    """Every course besides Japanese that this build carries, by language code, in the order the first screen lists them."""
    out = {}
    c = urdu_course() if (SHOW_URDU if urdu is None else urdu) else None
    if c:
        out['ur'] = c
    c = english_course()
    if c:
        out['en'] = c
    for unit in OPEN_UNITS:
        c = open_course(unit)
        if c:
            out[c['language']['code']] = c
            pack = SPEAKING_PACKS.get(c['language']['code'])
            if pack and os.path.exists(pack):
                c['speaking'], more = pack_speaking(c['language'], lesson_pack.load(pack))
                c['items'] = c['items'] + more
    return out


def pack_speaking(lang, pack):
    """The Speaking lessons of a course from its lesson pack (lessons/README.md): every phrase a draft until a role with a
    number is in checked_by, its id carrying the language. The pack's own verse is not used here (Reading has the verse)."""
    code, name, status = lang['code'], lang['name'], pack['review']['status']
    assert pack['language']['code'] == code, (pack['id'], code)
    speaking, items = [], []
    for n, L in enumerate(pack['lessons'], 1):
        where = {'en': '%s, Speaking: %s' % (name['en'], L['title']['en']), 'ja': '%s・話す：%s' % (name['ja'], L['title']['ja'])}
        phrases = []
        for p in L['phrases']:
            st = state(p.get('checked_by'), status)
            phrases.append({'id': '%s:%s' % (code, p['id']), 'text': p['text'], 'reading': '', 'pronunciation': p.get('pronunciation', ''), 'meaning': p['meaning'],
                            'parts': p.get('parts'), 'ruby': None, 'state': st})
            items.append({'id': 'phrase:%s:%s' % (code, p['id']), 'kind': 'phrase', 'lang': code, 'where': where, 'text': p['text'], 'reading': '',
                          'pronunciation': p.get('pronunciation', ''), 'meaning': p['meaning'], 'state': st})
        states = {p['state'] for p in phrases}
        speaking.append({'id': '%s-s%d' % (code, n), 'title': L['title'], 'goal': L['goal'], 'note': L['note'], 'verses': [], 'phrases': phrases,
                         'state': 'checked' if states == {'checked'} else 'review' if 'draft' not in states else 'draft'})
    return speaking, items

def jpnm_course(data=None, cards=None):
    """Reading units 1 to 5 in the Freedom Bible, or None (with a message) when its built text is not there.

    Every verse is read from the built Freedom Bible text (t/jpnm, made by scripts/build_workspace.py from the eBible.org
    USFM), and the pieces of the card must join back into it exactly. The cuts, readings, romaji, meanings, words and notes
    are the card file's machine draft; every item carries its state, a draft until a role with a number is in checked_by.
    The ids carry "jpnm", so nothing a learner keeps for one Bible (the review ladder, what was written) is mixed with another."""
    data, C = data or WS_DATA, lesson_pack.load(cards or JPNM_CARDS)
    if not os.path.exists(os.path.join(data, 't', C['text'], 'Jhn', '3.json')):
        print('learn_pack: the built Freedom Bible text is not in %s. The Freedom Bible is left out of this build. '
              'Run scripts/build_workspace.py first (it needs data/raw/jpnm, see scripts/fetch_data.sh).' % os.path.relpath(data, ROOT), file=sys.stderr)
        return None
    by_card = {c['ref']: c for c in C['cards']}
    refs = dict(UNIT_REFS, **{v['ref']: v['reference'] for v in lesson_pack.load(lesson_pack.JAPANESE)['verses']})  # the app's own names of the verses
    verses, reading, items = [], [], []
    for unit, ref, why, pray in [(1,) + r for r in READING] + [(u,) + r for u, rs in ((2, READING2), (3, READING3), (4, READING4), (5, READING5)) for r in rs if r[0] in by_card]:
        c, (book, ch, n) = by_card[ref], ref.split('.')
        text = ''.join(seg[0] for seg in lesson_pack.load(os.path.join(data, 't', C['text'], book, ch + '.json'))['v'][n])
        assert ''.join(p['ja'] for p in c['pieces']) == text, '%s: the pieces of the Freedom Bible card are not the verse' % ref
        st = state(c.get('checked_by'))
        pieces = [{'id': 'piece:jpnm:%s:%d' % (ref, i + 1), 'text': p['ja'], 'reading': p['yomi'], 'pronunciation': p['romaji'], 'meaning': p['en'],
                   'ruby': ruby(p['ja'], p['yomi']), 'state': st} for i, p in enumerate(c['pieces'])]
        words = [{'id': 'jpnm:%s:%s' % (ref, w['ja']), 'text': w['ja'], 'reading': w['yomi'], 'meaning': w['en'], 'ruby': ruby(w['ja'], w['yomi']), 'state': st}
                 for w in c['words']]
        bsb = os.path.join(data, 't', 'bsb', book, ch + '.json')  # the whole verse in English, where the build has the Berean Standard Bible (public domain)
        english = lesson_pack.load(bsb)['v'].get(n) if os.path.exists(bsb) else None
        if isinstance(english, list):
            english = ''.join(seg[0] for seg in english)
        verses.append({'id': 'verse:jpnm:' + ref, 'ref': ref, 'reference': refs[ref], 'text': text, 'pieces': pieces, 'words': words, 'hear': c.get('hear'), 'state': st,
                       'english': english or None})
        reading.append({'id': 'read-' + ref, 'ref': ref, 'why': why, 'pray': pray, 'state': st, 'unit': unit})
        where = {'en': 'Reading (Freedom Bible), ' + refs[ref]['en'], 'ja': '読む（フリーダム・バイブル）：' + refs[ref]['ja']}
        items.append({'id': 'verse:jpnm:' + ref, 'kind': 'verse', 'where': where, 'text': text, 'reading': ' '.join(p['reading'] for p in pieces),
                      'pronunciation': ' '.join(p['pronunciation'] for p in pieces), 'meaning': ' '.join(p['meaning'] for p in pieces), 'state': st})
        items += [{'id': p['id'], 'kind': 'piece', 'where': where, 'text': p['text'], 'reading': p['reading'], 'pronunciation': p['pronunciation'],
                   'meaning': p['meaning'], 'state': st} for p in pieces]
        items += [{'id': 'word:' + w['id'], 'kind': 'word', 'where': where, 'text': w['text'], 'reading': w['reading'], 'pronunciation': '',
                   'meaning': w['meaning'], 'state': st} for w in words]
    bible = {'version': 'フリーダム・バイブル', 'credit': {'en': 'Freedom Bible (フリーダム・バイブル), eBible.org, public domain', 'ja': 'フリーダム・バイブル（eBible.org、パブリックドメイン）'}}  # the licence and the source are on the sources page (../sources/), linked beside the credit
    return {'bible': bible, 'verses': verses, 'reading': reading, 'items': items}


def build(verses=True, urdu=None, kougo=None):
    """Everything the two pages need, as one dict. The Japanese Bible of Reading and Translating is the Freedom Bible
    (jpnm_course). kougo=None follows SHOW_KOUGO: on, the Kougo-yaku verses are in the data as well (the top-level verses,
    as before) and the Freedom Bible is under 'jpnm', and the page loads the one the learner picked; off, the top-level
    verses are the Freedom Bible's and nothing of the Kougo-yaku is in the data. verses=False (a build without the
    Kougo-yaku text) leaves the Kougo-yaku verses out. With no Bible text at all the Reading and Translating tracks are
    empty and say so, and the Speaking track is whole. urdu=None follows SHOW_URDU; with Urdu off, or its text missing,
    no key is added for it."""
    kougo = SHOW_KOUGO if kougo is None else kougo
    verses = verses and kougo
    pack = lesson_pack.with_cards(lesson_pack.load(lesson_pack.JAPANESE))
    status = pack['review']['status']
    lang = pack['language']
    cards = {c['ref']: c for c in lesson_pack.load(CARDS)['cards']}
    by_ref = {v['ref']: v for v in pack.get('verses', [])}
    items = []  # every thing a verifier can look at, in the order of the tracks

    out_verses, reading = [], []
    for ref, why, pray in READING if verses else []:
        v, st = by_ref[ref], state(cards[ref].get('checked_by'))
        pieces = [dict(p, id='piece:%s:%d' % (ref, i + 1), ruby=ruby(p['text'], p['reading']), state=st) for i, p in enumerate(v['pieces'])]
        words = [dict(w, id='%s:%s' % (ref, w['text']), ruby=ruby(w['text'], w['reading']), state=st) for w in v['words']]
        out_verses.append({'id': 'verse:' + ref, 'ref': ref, 'reference': v['reference'], 'text': v['text'], 'pieces': pieces, 'words': words,
                           'hear': v.get('hear'), 'state': st})
        reading.append({'id': 'read-' + ref, 'ref': ref, 'why': why, 'pray': pray, 'state': st})
        where = {'en': 'Reading, ' + v['reference']['en'], 'ja': '読む：' + v['reference']['ja']}
        items.append({'id': 'verse:' + ref, 'kind': 'verse', 'where': where, 'text': v['text'], 'reading': ' '.join(p['reading'] for p in v['pieces']),
                      'pronunciation': ' '.join(p['pronunciation'] for p in v['pieces']), 'meaning': ' '.join(p['meaning'] for p in v['pieces']), 'state': st})
        items += [{'id': p['id'], 'kind': 'piece', 'where': where, 'text': p['text'], 'reading': p['reading'], 'pronunciation': p['pronunciation'],
                   'meaning': p['meaning'], 'state': st} for p in pieces]
        items += [{'id': 'word:' + w['id'], 'kind': 'word', 'where': where, 'text': w['text'], 'reading': w['reading'], 'pronunciation': '',
                   'meaning': w['meaning'], 'state': st} for w in words]

    speaking, phrase_ids = [], {}
    for L in pack['lessons']:
        phrases = []
        for p in L['phrases']:
            st = state(p.get('checked_by'), status)
            q = dict({k: p[k] for k in p if k != 'checked_by'}, ruby=ruby(p['text'], p['reading']), state=st)
            phrases.append(q)
            phrase_ids[p['id']] = L['id']
            items.append({'id': 'phrase:' + p['id'], 'kind': 'phrase', 'where': {'en': 'Speaking, ' + L['title']['en'], 'ja': '話す：' + L['title']['ja']},
                          'text': p['text'], 'reading': p['reading'], 'pronunciation': p['pronunciation'], 'meaning': p['meaning'], 'state': st})
        states = {p['state'] for p in phrases}
        speaking.append({'id': L['id'], 'title': L['title'], 'goal': L['goal'], 'note': L['note'], 'verses': [r for r in L['verses'] if verses],
                         'phrases': phrases, 'state': 'checked' if states == {'checked'} else 'review' if 'draft' not in states else 'draft'})

    conversations = []
    for c in CONVERSATIONS:
        for who, pid in c['turns']:
            assert who in ('friend', 'you') and pid in phrase_ids, (c['id'], who, pid)  # only phrases that are in the pack
        assert c['lesson'] in {L['id'] for L in speaking}, c['id']
        assert len(c['wrong']) >= 2 and not set(c['wrong']) & {pid for _, pid in c['turns']} and set(c['wrong']) <= set(phrase_ids), c['id']
        conversations.append(dict(c, state='draft'))  # the arrangement itself has no checked_by yet
        title = next(L['title'] for L in speaking if L['id'] == c['lesson'])
        text = {pid: p for L in speaking for p in L['phrases'] for pid in [p['id']]}
        items.append({'id': 'conversation:' + c['id'], 'kind': 'conversation', 'where': {'en': 'Speaking, ' + title['en'], 'ja': '話す：' + title['ja']},
                      'text': ' / '.join(text[pid]['text'] for _, pid in c['turns']), 'reading': ' / '.join(text[pid]['reading'] for _, pid in c['turns']),
                      'pronunciation': ' / '.join(text[pid]['pronunciation'] for _, pid in c['turns']),
                      'meaning': ' / '.join(text[pid]['meaning'] for _, pid in c['turns']), 'state': 'draft'})

    bible = pack.get('bible') or {}
    jp = jpnm_course()
    bibles = [dict(b, ready=bool(jp) if b['id'] == 'jpnm' else bool(verses) if b['id'] == 'kougo' else b['ready']) for b in BIBLES]
    if not kougo:
        bibles = [dict(b, note=KOUGO_OFF, year='') if b['id'] == 'kougo' else b for b in bibles]  # the line gives the year
    out = {
        'name': NAME, 'name_ja': NAME_JA, 'old_key': 'ows-' + pack['id'],
        'language': {k: lang[k] for k in ('code', 'name', 'listener', 'direction', 'speech')}, 'for': ENGLISH,
        'bible': dict({'version': bible.get('version', ''), 'credit': bible.get('credit')}, id='kougo') if verses else None,
        'bibles': bibles, 'verses': out_verses, 'reading': reading, 'speaking': speaking, 'conversations': conversations,
        'measures': measures(), 'items': items,
    }
    if jp:
        jbible = dict(jp['bible'], id='jpnm')
        if verses:  # both Bibles: the Kougo-yaku at the top as before, the Freedom Bible beside it; its items go first on the verifier page
            out['jpnm'] = {'bible': jbible, 'verses': jp['verses'], 'reading': jp['reading']}
            out['items'] = jp['items'] + items
        else:  # the Freedom Bible alone
            out.update(bible=jbible, verses=jp['verses'], reading=jp['reading'], items=jp['items'] + items)
    cs = courses(urdu)
    if 'ur' in cs:
        out['urdu'] = cs['ur']  # the name the Urdu course has had since 2026-12-07 (tests and the walk read it)
    out['courses'] = cs
    import learn_pairs  # mix and match: the verse units of any two languages with a Bible here (scripts/learn_pairs.py)
    pr = learn_pairs.pairs(cs, jp, out['language'])
    if pr:
        out['pairs'] = pr
    return out


def fill(s, page='app', verses=True, urdu=None):
    """A page of the app (frontends/learn/index.html or check.html) with the name, the data, the shared script and, for the
    app, the pack's own pronunciation helper in it."""
    data = build(verses, urdu)
    if page == 'check':  # the verifier page needs the items, and where a voice memo can be sent (empty: not open yet)
        conf = lesson_pack.load(CHECK_CONF)
        cs = data.get('courses') or {}
        data = dict({k: data[k] for k in ('name', 'language', 'items')}, voice={'form': conf.get('voice_form', ''), 'entry': conf.get('item_entry', ''), 'lang': conf.get('language_entry', '')})
        data['courses'] = {}
        for code, course in cs.items():  # each course's items after the Japanese ones, marked with their language, and the credit of its text
            data['items'] = data['items'] + course['items']
            data['courses'][code] = {k: course[k] for k in ('language', 'for', 'check_language', 'state', 'bible', 'roman', 'draft_note', 'safety')}
        if 'ur' in cs:
            data['urdu'] = data['courses']['ur']
        # after every course: the review sets, each shown only on its own address (?set=ui, ?set=nagoya, ?set=mikawa)
        set_items, data['sets'] = review_sets.sets()
        data['items'] = data['items'] + set_items
    with open(os.path.join(ROOT, 'frontends', 'learn', 'common.js'), encoding='utf8') as f:
        common = f.read()
    helper = ''
    if '__PRONOUNCE__' in s:
        pack = lesson_pack.load(lesson_pack.JAPANESE)
        if pack.get('pronounce'):
            with open(os.path.join(os.path.dirname(lesson_pack.JAPANESE), pack['pronounce']), encoding='utf8') as f:
                helper = f.read()
        assert s.count('__PRONOUNCE__') == 1
        s = s.replace('__PRONOUNCE__', helper)
    if '__PLAY__' in s:  # the app only: three more ways to practice a lesson
        assert s.count('__PLAY__') == 1
        with open(os.path.join(ROOT, 'frontends', 'learn', 'play.js'), encoding='utf8') as f:
            s = s.replace('__PLAY__', f.read().replace('</', '<\\/'))
    assert s.count('__DATA__') == 1 and s.count('__COMMON__') == 1
    s = s.replace('__COMMON__', common.replace('</', '<\\/'))
    s = s.replace('__DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
    s = s.replace('__NAME_JA__', NAME_JA).replace('__NAME__', NAME)  # after the data: the screen-text set quotes lines that hold the name
    left = re.findall(r'__[A-Z_]+__', s)
    assert not left, left
    return s


def manifest():
    """The web app manifest of /learn/ (installable, opens on its own). The colors are the paper and navy of design/tokens.css;
    the icons are the app's own (the Open Scripture Systems ring with a G), beside the page."""
    icon = lambda size, purpose='any': {'src': './icon-%s.png' % size, 'sizes': '%s' % size.split('-')[0] + 'x' + size.split('-')[0], 'type': 'image/png', 'purpose': purpose}
    return json.dumps({'id': './', 'name': NAME, 'short_name': NAME, 'description': 'Learn to read Scripture and talk about the Gospel in another language. Free, no account.',
                       'start_url': './', 'scope': './', 'display': 'standalone', 'lang': 'en', 'background_color': '#f3f1f1', 'theme_color': '#1f3a5f',
                       'icons': [icon('192'), icon('512'), icon('512-maskable', 'maskable')]}, ensure_ascii=False, indent=1) + '\n'


def worker(site_learn):
    """The service worker for a built site: frontends/learn/sw.js with a version in its cache name. The version is a hash of
    the files the worker keeps (FILES in sw.js), read from the built folder, so every release that changes the app changes
    the worker, and the browser then replaces the whole cache. Call it after both pages are built."""
    with open(os.path.join(ROOT, 'frontends', 'learn', 'sw.js'), encoding='utf8') as f:
        s = f.read()
    assert s.count('__BUILD__') == 1
    files = re.findall(r"'(\.\.?/[^']*)'", re.search(r'var FILES = \[(.*?)\];', s, flags=re.S).group(1))
    h = hashlib.sha256(s.encode())
    for name in files:
        path = os.path.normpath(os.path.join(site_learn, name, 'index.html' if name.endswith('/') else ''))
        with open(path, 'rb') as f:
            h.update(name.encode() + b'\0' + f.read())
    return s.replace('__BUILD__', h.hexdigest()[:12])


# The files that go beside the page: the app's icons, its mark in light and dark, and its screen text in the languages
# that are a file each (Spanish, Chinese, French: frontends/learn/common.js reads them, mts/review_sets.py checks them).
ASSETS = ('icon-192.png', 'icon-512.png', 'icon-512-maskable.png', 'apple-touch-icon.png', 'mark.svg', 'mark-dark.svg') + tuple('ui-%s.json' % c for c in review_sets.LANGS)


if __name__ == '__main__':
    d = build()
    count = lambda st: sum(1 for i in d['items'] if i['state'] == st)
    print('%s: %d verses, %d speaking lessons, %d conversations, %d items (%d checked, %d in review, %d draft)' % (
        d['name'], len(d['verses']), len(d['speaking']), len(d['conversations']), len(d['items']), count('checked'), count('review'), count('draft')))
    u = d.get('urdu')
    print('Urdu: %s' % ('%d verses, %d lessons, %d words, %d items, all %s' % (len(u['verses']), len(u['reading']), len(u['words']), len(u['items']), u['state']) if u else
                        'off (OWS_URDU=0)' if not SHOW_URDU else 'left out: its text is not built'))
