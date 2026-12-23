#!/usr/bin/env python3
"""The word ring of the home page, one per page language (Kentaro, 2026-12-16: "make the ring different per language ...
Always have the Greek and Aramaic and the ancient languages, but also have the target language in the ring").

Every ring keeps the three ancient words of the group's mark (Greek ΛΟΓΟΣ, Hebrew דבר, Aramaic ܡܠܬܐ in Syriac script)
and adds the word that stands for λόγος in John 1:1 of an open Bible in the page's language:
  en  WORD    Berean Standard Bible (public domain), "In the beginning was the Word"
  es  VERBO   Reina-Valera 1909 (on the sources page), and in the repo the eBible.org Spanish text of the learning app
              (frontends/learn/pair-verses.json, Jhn.1.1: "En un principio era el Verbo")
  fr  PAROLE  Louis Segond 1910 (public domain), "Au commencement était la Parole"; the repo has no French Bible, only
              this line as the French of "In the beginning was the Word" in frontends/learn/ui-fr.json
  zh  道      Chinese Union Version 1919 (on the sources page), "太初有道" (also in frontends/learn/ui-zh.json)
  ja  the group's own mark unchanged: 御言葉, みことば, コトバ (frontends/brand/README.md)

Not a new drawing method: this reuses the logo's own builder (build_logo.py in the private planning repo,
claude-master-index/private/scripture-systems/logo), which shapes each word with HarfBuzz from SIL Open Font License
fonts and outlines it, so the rings look the same on every computer. Point OSS_LOGO at that folder and run:

  OSS_LOGO=~/coding/claude-master-index/private/scripture-systems/logo python3 scripts/build_rings.py

It writes frontends/home/rings/ring-<lang>.svg and ring-<lang>-dark.svg; the site build copies the folder.
"""
import os, sys

LOGO = os.path.expanduser(os.environ.get('OSS_LOGO', '~/coding/claude-master-index/private/scripture-systems/logo'))
sys.path.insert(0, LOGO)
import build_logo as bl  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontends', 'home', 'rings')
MARK = list(bl.WORDS)  # the six words of the group's mark, as the logo builder has them
ANCIENT = [w for w in MARK if w[0] in ('greek', 'hebrew', 'aramaic')]
TARGET = {
    'en': ('english', 'jp', 'WORD', 0.92, 0.0),
    'es': ('spanish', 'jp', 'VERBO', 0.92, 0.0),
    'fr': ('french', 'jp', 'PAROLE', 0.92, 0.0),
    'zh': ('chinese', 'jp', '道', 1.00, 0.0),
}
NAMES = {'en': 'Word', 'es': 'Verbo', 'fr': 'Parole', 'zh': '道', 'ja': 'みことば'}


def words(lang):
    if lang == 'ja':
        return list(MARK)
    t = TARGET[lang]
    # Greek, the page's word, Hebrew, the page's word, Aramaic, the page's word: the page's own word in every second place
    return [ANCIENT[0], t, ANCIENT[1], t, ANCIENT[2], t]


def main():
    os.makedirs(OUT, exist_ok=True)
    bl.PREC = 0
    for lang in ('en', 'ja', 'es', 'fr', 'zh'):
        bl.WORDS = words(lang)
        for sfx, fg, accent in (('', bl.INDIGO, bl.VERMILION), ('-dark', bl.PALE, bl.BRIGHT)):
            body = bl.ring_svg_body(fg, accent, 'dense', compact=True)
            svg = bl.svg(1000, 1000, body, title='ΛΟΓΟΣ, דבר, ܡܠܬܐ, ' + NAMES[lang])
            p = os.path.join(OUT, 'ring-%s%s.svg' % (lang, sfx))
            open(p, 'w', encoding='utf8').write(svg)
            print('%-22s %7d bytes' % (os.path.basename(p), len(svg.encode())))


if __name__ == '__main__':
    main()
