"""The wall of the home page (Kentaro, 2026-12-16: "Jericho wall: where's the wall? The wall animation of breaking as you
scroll down, of a bunch of words or something like that, as the color changes"; and "The ring goes, and it pours through
the wall of language. Language is separating, and it just changes colors").

A wall of bricks, each brick the word for "language" in one language, and a stream of the ring's words that pours down
from the ring above (the ring thread behind the statement; there is one ring, 2026-12-17) and breaks the wall open, which shows the call under it. Everything here is decoration: the wall, the ring
and the stream are aria-hidden and marked translate="no" (the page's language script must not rewrite them), and the call
(the h2 #call of frontends/home/group.html) is the text a reader and a screen reader get.

The brick words (the word that means "language"):
  - three from Scripture, on the two days languages divided and met: Hebrew שָׂפָה (Genesis 11:1, "one language",
    Strong's H8193), Aramaic לִשָּׁן (Daniel 3:4, "languages", H3961) and Greek γλῶσσα (Acts 2:4, "other tongues", G1100);
  - the site's own languages: language, 言語, 语言, lengua, idioma, langue;
  - and common dictionary words of other large languages, not yet checked by a native reader: 언어, لغة, भाषा, язык,
    زبان, língua, Sprache, lugha, bahasa, wika, ภาษา, ngôn ngữ.

The motion is set by one number, --p (0 to 1, how far the wall's track has scrolled), written by the page's script with
the interaction kit's OWS.onScroll (design/kit.js); each brick's own share of the break (--r, --f) is baked here, so every
build and every screenshot is the same. Without scripts, or with less motion asked for, the wall stands already open.
"""
import html
import random

BRICKS = [
    ('he', 'שָׂפָה'), ('arc', 'לִשָּׁן'), ('grc', 'γλῶσσα'),
    ('en', 'language'), ('ja', '言語'), ('zh-Hans', '语言'), ('es', 'lengua'), ('es', 'idioma'),
    ('fr', 'langue'), ('ko', '언어'), ('ar', 'لغة'), ('hi', 'भाषा'), ('ru', 'язык'), ('ur', 'زبان'), ('pt', 'língua'),
    ('de', 'Sprache'), ('sw', 'lugha'), ('id', 'bahasa'), ('tl', 'wika'), ('th', 'ภาษา'), ('vi', 'ngôn ngữ'),
]
# The middle of every row, where the wall breaks first and the only part a phone shows, is the site's own languages, each
# once (the group's owner, 2026-12-25: "multilingual is the way it's going"; until then Japanese and Chinese alone).
TARGET = [('en', 'language'), ('es', 'lengua'), ('zh-Hans', '语言'), ('fr', 'langue'), ('ur', 'زبان'), ('ja', '言語')]
MIDDLE = range(9, 11)
RTL = {'he', 'arc', 'ar', 'ur'}
ROWS, PER_ROW = 9, 20  # 20 bricks a row covers 2560 pixels at the largest brick size

# The stream: the ring's words, falling. Syriac stays in the ring alone (it is drawn there as outlines; as live text it
# would be empty boxes on many computers). The page's own word is one span per language, and the page's CSS shows the
# one that matches <html lang> (the same word as in its ring, scripts/build_rings.py).
OWN = [('en', 'Word'), ('ja', 'みことば'), ('es', 'Verbo'), ('fr', 'Parole'), ('zh-Hans', '道')]
STREAM = 14


def _span(lang, text, cls, style):
    d = ' dir="rtl"' if lang in RTL else ''
    return '<span class="%s" lang="%s"%s style="%s">%s</span>' % (cls, lang, d, style, html.escape(text))


def markup():
    rnd = random.Random(1216)  # a fixed seed: the same wall in every build
    rows = []
    k = 0
    for r in range(ROWS):
        bricks = []
        for i in range(PER_ROW):
            if i in MIDDLE:
                lang, text = TARGET[(i + r) % len(TARGET)]
            else:
                lang, text = BRICKS[(k * 7 + r * 3) % len(BRICKS)]
                k += 1
            side = (i - (PER_ROW - 1) / 2) / ((PER_ROW - 1) / 2)  # the rows are centred, so a brick's place in its row is its side
            side = max(-1, min(1, side + rnd.uniform(-0.06, 0.06)))
            style = '--s:%.2f;--a:%.2f;--r:%.2f;--f:%.2f' % (side, abs(side), rnd.uniform(-1, 1), rnd.uniform(0.4, 1))
            bricks.append(_span(lang, text, 'ows-brick', style))
        rows.append('<div class="ows-wall-row">%s</div>' % ''.join(bricks))
    stream = []
    for i in range(STREAM):
        x = '--i:%d;--x:%.2f' % (i, rnd.uniform(-1, 1))
        if i % 3 == 0:
            stream.append(_span('grc', 'ΛΟΓΟΣ', 'ows-drop', x))
        elif i % 3 == 1:
            stream.append(_span('he', 'דבר', 'ows-drop', x))
        else:
            own = ''.join('<span lang="%s">%s</span>' % (l, html.escape(t)) for l, t in OWN)
            stream.append('<span class="ows-drop ows-own" style="%s">%s</span>' % (x, own))
    return ('<div class="ows-wall-stream" aria-hidden="true" translate="no">%s</div>\n'
            '    <div class="ows-wall-bricks" aria-hidden="true" translate="no">%s</div>' % (''.join(stream), ''.join(rows)))
