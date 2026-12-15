"""Inline JSON data into each page template (one self-contained page each). The Word Study template serves both
the Greek and the Hebrew page; markers like /*H1*/ are filled per page."""
import os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HE_SRC_GREEK = ('Greek words, lemmas, glosses and morphology: STEPBible TAGNT (CC BY 4.0, Tyndale House Cambridge), NA28 words. '
                'Renderings: Berean Standard Bible (public domain), unfoldingWord Literal and Simplified Texts (CC BY-SA 4.0), STEPBible glosses.'
                ' Lexicon entries: Abbott-Smith (1922) through STEPBible TBESG (CC BY 4.0), markup simplified.')
HE_SRC = ('Hebrew words, lemmas and glosses: STEPBible TAHOT (CC BY 4.0, Tyndale House Cambridge), Leningrad Codex based. '
          'Renderings: Berean Standard Bible (public domain), STEPBible glosses. Forms are shown without cantillation marks, with their STEPBible gloss in English word order. '
          'Word class and the other entries for a word: STEPBible TBESH (CC BY 4.0). '
          'Words from the same root: Open Scriptures Hebrew Bible lexical index (CC BY 4.0), which follows the roots of Brown-Driver-Briggs. '
          'Lexicon entries: Brown-Driver-Briggs (1906) from the Open Scriptures Hebrew Lexicon (CC BY 4.0).')
PAGES = [  # (template folder, data file, output folder, replacements)
    ('highlight', 'passages.json', 'highlight', {}),
    ('guide', 'guides.json', 'guide', {}),
    ('study', 'lexicon.json', 'study', {}),
    ('study', 'hlexicon.json', 'hstudy', {
        '/*TITLE*/Greek Word Study': 'Hebrew Word Study', '/*H1*/Greek Word Study': 'Hebrew Word Study',
        '/*LEDE*/Every word of the Greek New Testament: where it appears, the forms it takes, how open English translations carry it, and other Greek words they translate the same way.':
            'Every word of the Hebrew Old Testament: where it appears, the forms it takes, how open English renderings carry it, and other Hebrew words they translate the same way.',
        '/*PH*/σκηνόω, skenoo, dwell, G4637': 'חֶסֶד, hesed, kindness, H2617',
        '/*SRC*/' + HE_SRC_GREEK: HE_SRC, 'lists other Greek words': 'lists other Hebrew words',
        'Find a word: Greek, English gloss': 'Find a word: Hebrew, English gloss'}),
    ('factbook', 'factbook.json', 'factbook', {}),
    ('browser', 'browser.json', 'browser', {}),
    ('passage', 'passage-guides.json', 'passage', {}),
]
for tpl_dir, data, out_dir, rep in PAGES:
    s = open(os.path.join(root, 'frontends', tpl_dir, 'template.html'), encoding='utf8').read()
    for a, b in rep.items():
        assert a in s, (out_dir, a[:50])
        s = s.replace(a, b)
    for m in ('/*TITLE*/', '/*H1*/', '/*LEDE*/', '/*PH*/', '/*SRC*/'):
        s = s.replace(m, '')
    d = open(os.path.join(root, 'frontends', data), encoding='utf8').read().replace('</', '<\\/')
    out = os.path.join(root, 'frontends', out_dir, 'dist', 'index.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    # A page with a basemap (the Factbook's place map): frontends/<page>-map.json, made by scripts/build_factbook_map.py.
    mp = os.path.join(root, 'frontends', out_dir + '-map.json')
    if '/*MAP*/null' in s:
        s = s.replace('/*MAP*/null', open(mp, encoding='utf8').read() if os.path.exists(mp) else 'null')
    open(out, 'w', encoding='utf8').write(s.replace('/*DATA*/null', d))
    print(out, os.path.getsize(out))
