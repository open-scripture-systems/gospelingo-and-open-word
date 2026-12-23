"""python3 -m numbers_names check --tagnt FILE [FILE ...] --text verses.tsv      every question about a whole text, one per line
python3 -m numbers_names measure --tagnt FILE [FILE ...] --text verses.tsv    in how many verses the text has each form of the names table

verses.tsv has a verse a line: the reference as TAGNT writes it (Jhn.3.16), a tab, the text. A .jsonl file with ref and text works too.
"""
import argparse, json, sys

from . import check_verse, form_spans, load_names, read_tagnt


def read_text(path):
    out = {}
    with open(path, encoding='utf-8-sig') as f:
        for line in f:
            if not line.strip():
                continue
            if path.endswith('.jsonl'):
                row = json.loads(line)
                out[row['ref']] = row.get('text', '')
            else:
                ref, _, text = line.rstrip('\n').partition('\t')
                out[ref.strip()] = text
    return out


def check(verses, text, names):
    """(ref, finding) for every verse the text has, in the order of the Greek; and the counts added up."""
    refs, total, out = list(verses), {}, []
    for i, ref in enumerate(refs):
        if not text.get(ref):
            continue
        near = {w['strong'] for k in (i - 1, i + 1) if 0 <= k < len(refs) for w in verses[refs[k]]}
        found, counts = check_verse(verses[ref], text[ref], names, near)
        out += [(ref, f) for f in found]
        total = {k: total.get(k, 0) + n for k, n in counts.items()}
    return out, total


def measure(verses, text, names):
    """For each name, in how many verses whose Greek has it the text has each form: {strong: {form: (hits, verses, first)}}."""
    out = {}
    for s, n in names.items():
        have = sorted(r for r, ws in verses.items() if text.get(r) and any(w['strong'] == s for w in ws))
        out[s] = {f: (sum(bool(form_spans(text[r], f)) for r in have), len(have), next((r for r in have if form_spans(text[r], f)), ''))
                  for f in n['forms']}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='numbers_names', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['check', 'measure'])
    ap.add_argument('--tagnt', nargs='+', required=True, help="STEPBible's TAGNT text files")
    ap.add_argument('--text', required=True, help='your translation, .tsv or .jsonl')
    ap.add_argument('--names', default='ja', help='ja (comes with the package) or your own .json table')
    ap.add_argument('--edition', default='NA28', help='the Greek edition: NA28, NA27, Tyn, SBL, WH, Treg, TR or Byz')
    a = ap.parse_args(argv)
    verses, text, names = read_tagnt(a.tagnt, a.edition), read_text(a.text), load_names(a.names)
    if not any(r in text for r in verses):
        ap.error('no verse of %s is in the Greek files. References must look like Jhn.3.16, with the book codes of TAGNT.' % a.text)
    if a.cmd == 'measure':
        for s, forms in measure(verses, text, names).items():
            for f, (hit, n, first) in forms.items():
                print('%s %s %s: in %d of %d verses (first %s)' % (s, names[s].get('english', ''), f, hit, n, first or '-'))
        return 0
    found, total = check(verses, text, names)
    for ref, f in found:
        print('\t'.join((ref, f['category'], f['what'], f['draft_words'], f['problem'])))
    print('%d questions. Numbers: %d of %d found. Names: %d of %d found.' % (
        len(found), total['numbers_found_in_draft'], total['numbers_in_greek'], total['names_found_in_draft'], total['names_in_greek']), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
