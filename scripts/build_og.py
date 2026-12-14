#!/usr/bin/env python3
"""The link-preview cards (og:image, 1200 by 630) of Gospelingo, Open Bible and the group, one per language.

Each card is the product's own mark (frontends/brand: the ring with a G for Gospelingo, the ring with an O for Open Bible,
the plain ring for the group), the product's name, its tagline and one line under it, in navy on paper, the same layout
family as the group's English card (og-image.png, which this script leaves alone). The text is outlined from open fonts
(SIL Open Font License) with HarfBuzz (hb-shape) and fontTools, so the SVG shows the same everywhere, and rsvg-convert
(librsvg) draws the PNG. The same tools build the ring logo itself (frontends/brand/README.md).

Writes frontends/brand/og/<product>-<lang>.svg and .png. The site serves them at /og/ (site_parts.copy_brand); the pages
name them through site_parts.og_image. Run it again after changing a line here; the outputs are kept in git, so a build
does not need the fonts.

    python3 scripts/build_og.py               every card whose fonts are present
    OSS_FONTS=DIR python3 scripts/build_og.py fonts from another folder

Fonts (OSS_FONTS, default the folder the ring logo is built from): LinBiolinum_RB_G.ttf (Latin, the ring's own face),
NotoSerifJP-Black.otf (Japanese, also the ring's), and for Simplified Chinese NotoSerifSC-Black.otf or NotoSansSC-Bold.otf;
a card whose font is missing is skipped with a note."""
import functools, json, os, re, subprocess
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAND = os.path.join(ROOT, 'frontends', 'brand')
OUT = os.path.join(BRAND, 'og')
FONT_DIR = os.environ.get('OSS_FONTS', os.path.expanduser('~/coding/claude-master-index/private/scripture-systems/logo/fonts'))
FONT_FILES = {'la': ['LinBiolinum_RB_G.ttf'], 'ja': ['NotoSerifJP-Black.otf'], 'zh': ['NotoSerifSC-Black.otf', 'NotoSansSC-Bold.otf']}
W, H = 1200, 630
PAPER, NAVY = '#fbfaf7', '#1f3a5f'  # the group card's own paper and ink (og-image.png), --brand in design/tokens.css

MARK = {'gospelingo': 'mark-g.svg', 'openword': 'mark-o.svg', 'oss': 'oss-mark-sm.svg'}
NAME = {
    'gospelingo': {'en': 'Gospelingo', 'ja': 'ゴスペリンゴ', 'es': 'Gospelingo', 'zh': 'Gospelingo'},
    'openword': {'en': 'Open Bible', 'ja': 'みんなのみことば', 'es': 'Open Bible', 'zh': 'Open Bible'},
    'oss': {'ja': 'みことば工房', 'es': 'Open Scripture Systems', 'zh': 'Open Scripture Systems'},
}
# Kentaro's wording, 2026-12-10 18:25 PT, word for word. The group's English card stays the one it has (og-image.png).
TEXT = {
    'gospelingo': {
        'en': ('Kingdom work in any language', 'Learn to read Scripture and share the gospel in another language. Free, no account.'),
        'ja': ('どの言語でも、神の国の働きを', '聖書を読み、ほかの言語で福音を伝えることを学ぶ。無料・登録不要。'),
        'es': ('La obra del Reino en cualquier idioma', 'Aprende a leer las Escrituras y a compartir el evangelio en otro idioma. Gratis, sin cuenta.'),
        'zh': ('用任何语言做天国的工作', '学习用另一种语言读圣经、传福音。免费，无需账号。'),
    },
    'openword': {
        'en': ('Seminary-level Bible study, open to every language', 'Any language and your language, side by side. Free and open source.'),
        'ja': ('神学校レベルの聖書研究を、すべての言語に', 'どの言語も、あなたの言語と並べて。無料のオープンソース。'),
        'es': ('Estudio bíblico de nivel de seminario, abierto a todos los idiomas', 'Cualquier idioma junto al tuyo. Gratis y de código abierto.'),
        'zh': ('神学院水平的圣经研究，向所有语言开放', '任何语言与你的语言并排对照。免费开源。'),
    },
    'oss': {
        'ja': ('聖書を、すべての言語にひらく', 'オープンなデータで作る、無料の聖書ツール。'),
        'es': ('Abriendo las Escrituras para cualquier idioma', 'Herramientas bíblicas gratuitas hechas con datos abiertos.'),
        'zh': ('向每一种语言打开圣经', '用开放数据打造的免费圣经工具。'),
    },
}
NO_START = set('、。，．・：；！？」』）)ー')  # a line never starts with these (kinsoku)

_fonts = {}


def font_path(key):
    for name in FONT_FILES[key]:
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p):
            return p
    return None


def font(key):
    if key not in _fonts:
        p = font_path(key)
        f = TTFont(p, fontNumber=0)
        _fonts[key] = (p, f, f.getGlyphSet(), f.getGlyphOrder(), f['head'].unitsPerEm)
    return _fonts[key]


@functools.lru_cache(maxsize=None)  # the line breaking measures the same text many times
def shape(key, text):
    p, _, _, order, _ = font(key)
    codes = ','.join('U+%04X' % ord(c) for c in text)
    env = dict(os.environ, LANG='en_US.UTF-8', LC_ALL='en_US.UTF-8')
    res = subprocess.run(['hb-shape', '--output-format=json', '--no-glyph-names', '--unicodes', codes, p],
                         capture_output=True, text=True, env=env, check=True)
    x, out = 0, []
    for g in json.loads(res.stdout):
        out.append((order[g['g']], x + g['dx'], g['dy']))
        x += g['ax']
    return tuple(out), x


def width(key, text, size):
    return shape(key, text)[1] * size / font(key)[4]


def paths(key, text, x, y, size):
    _, _, gs, _, upm = font(key)
    glyphs, _ = shape(key, text)
    k = size / upm
    out = []
    for name, gx, gy in glyphs:
        pen = SVGPathPen(gs)
        gs[name].draw(TransformPen(pen, (k, 0, 0, -k, x + gx * k, y - gy * k)))
        d = pen.getCommands()
        if d:
            out.append(d)
    return '<path d="%s"/>' % ' '.join(out) if out else ''


def tokens(text, lang, fine=False):
    """The pieces a line may break between: words for Latin text; for Japanese and Chinese the phrases between commas and
    full stops, or single characters (`fine`) when a phrase is too long for a line."""
    if lang in ('ja', 'zh'):
        if not fine:
            return [p for p in re.split(r'(?<=[、。，])', text) if p], ''
        out = []
        for c in text:
            if out and (c in NO_START):
                out[-1] += c
            else:
                out.append(c)
        return out, ''
    return text.split(' '), ' '


def wrap(text, lang, key, size, room, fine=False):
    parts, sep = tokens(text, lang, fine)
    lines, cur = [], ''
    for t in parts:
        nxt = cur + sep + t if cur else t
        if cur and width(key, nxt, size) > room:
            lines.append(cur)
            cur = t
        else:
            cur = nxt
    lines.append(cur)
    return lines


def balanced(text, lang, key, size, room, most):
    """Wrap into at most `most` lines, shrinking the size until it fits, then even out the lines (no lone last word).
    Japanese and Chinese first shrink (to at most 80 percent) so that each phrase stays whole on its line."""
    if lang in ('ja', 'zh'):
        floor = size * 0.8
        while size > floor and any(width(key, p, size) > room for p in tokens(text, lang)[0]):
            size *= 0.97
    while True:
        # single characters only when a phrase still does not fit; the choice holds for the evening out below
        fine = lang in ('ja', 'zh') and any(width(key, p, size) > room for p in tokens(text, lang)[0])
        lines = wrap(text, lang, key, size, room, fine)
        if len(lines) <= most:
            break
        size *= 0.95
    if len(lines) > 1:  # the narrowest room that still gives the same number of lines
        lo, hi = room * 0.5, room
        for _ in range(20):
            mid = (lo + hi) / 2
            if len(wrap(text, lang, key, size, mid, fine)) <= len(lines):
                hi = mid
            else:
                lo = mid
        lines = wrap(text, lang, key, size, hi, fine)
    return lines, size


def mark_body(product):
    s = open(os.path.join(BRAND, MARK[product]), encoding='utf8').read()
    s = re.sub(r'^<svg[^>]*>', '', s.strip()).replace('</svg>', '')
    return re.sub(r'<title>.*?</title>', '', s)


def card(product, lang):
    tag, sub = TEXT[product][lang]
    name = NAME[product][lang]
    key = 'la' if lang in ('en', 'es') else lang
    nkey = 'la' if re.match(r'^[ -~]+$', name) else key
    ring = 300
    x0, gap = 84, 64
    tx = x0 + ring + gap
    room = W - tx - 80
    name_size = 44
    tag_lines, tag_size = balanced(tag, lang, key, 64 if key == 'la' else 60, room, 2)
    sub_lines, sub_size = balanced(sub, lang, key, 30 if key == 'la' else 28, room, 3)
    lead_t, lead_s = tag_size * 1.18, sub_size * 1.45
    block = name_size + 30 + lead_t * len(tag_lines) + 18 + lead_s * len(sub_lines)
    top = (H - block) / 2
    y = top + name_size
    body = ['<g fill="%s" opacity="0.8">%s</g>' % (NAVY, paths(nkey, name, tx, y, name_size))]
    y += 30
    for ln in tag_lines:
        y += lead_t
        body.append('<g fill="%s">%s</g>' % (NAVY, paths(key, ln, tx, y - tag_size * 0.22, tag_size)))
    y += 18
    for ln in sub_lines:
        y += lead_s
        body.append('<g fill="%s" opacity="0.8">%s</g>' % (NAVY, paths(key, ln, tx, y - sub_size * 0.3, sub_size)))
    k = ring / 1000
    mark = '<g transform="translate(%d %.1f) scale(%.3f)">%s</g>' % (x0, (H - ring) / 2, k, mark_body(product))
    label = '%s: %s' % (name, tag)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
            '<title>%s</title><rect width="100%%" height="100%%" fill="%s"/>\n%s\n%s\n</svg>\n'
            % (W, H, W, H, label, label, PAPER, mark, '\n'.join(body)))


def main():
    os.makedirs(OUT, exist_ok=True)
    made, skipped = [], []
    for product, langs in TEXT.items():
        for lang in langs:
            key = 'la' if lang in ('en', 'es') else lang
            if not font_path(key) or not font_path('la'):
                skipped.append('%s-%s (no %s font in %s)' % (product, lang, key, FONT_DIR))
                continue
            base = os.path.join(OUT, '%s-%s' % (product, lang))
            open(base + '.svg', 'w', encoding='utf8').write(card(product, lang))
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-b', PAPER, '-o', base + '.png', base + '.svg'], check=True)
            made.append(os.path.basename(base))
    print('made %d: %s' % (len(made), ' '.join(made)))
    for s in skipped:
        print('skipped', s)


if __name__ == '__main__':
    main()
