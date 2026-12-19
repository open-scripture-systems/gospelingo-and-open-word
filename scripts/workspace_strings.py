"""Every English interface string of the Study Workspace (frontends/workspace/*.js), for the language overlays.

The workspace writes its interface inline as { en: '...', ja: '...' } entries. Spanish, Chinese and French are overlay
files next to the code (frontends/workspace/ui-<code>.json) that map the English string to its translation; a string
an overlay lacks is shown in English. This script lists the English strings so a test can check each overlay is complete
(tests/test_workspace_i18n.py).

  python3 scripts/workspace_strings.py            the strings, one JSON list
  python3 scripts/workspace_strings.py --check    what each overlay lacks, or holds that the code no longer has
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WS = ROOT / 'frontends' / 'workspace'
CODES = ['es', 'zh', 'fr']
EN = re.compile(r"\ben:\s*'((?:[^'\\]|\\.)*)'")
COMMENT = re.compile(r"/\*.*?\*/", re.S)  # an example inside a comment is not a string of the page
ESC = re.compile(r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", re.S)
PLACE = re.compile(r"\{[a-z0-9]+\}|<[^>]+>|%[sd]")


def unescape(s):
    """A JavaScript single-quoted string literal as the text it stands for."""
    def one(m):
        x = m.group(1)
        if x[0] in 'ux' and len(x) > 1:
            return chr(int(x[1:], 16))
        return {'n': '\n', 't': '\t'}.get(x, x)
    return ESC.sub(one, s)


def extract():
    """The English strings in the order they are written, each once, with the files that hold it: [(text, [file, ...])]."""
    seen = {}
    for path in sorted(WS.glob('*.js')):
        for m in EN.finditer(COMMENT.sub('', path.read_text(encoding='utf8'))):
            s = unescape(m.group(1))
            if s.strip():
                seen.setdefault(s, [])
                if path.name not in seen[s]:
                    seen[s].append(path.name)
    return list(seen.items())


def placeholders(s):
    """What a translation must keep as it is: {p} slots, HTML tags and %s."""
    return sorted(PLACE.findall(s))


def overlay(code):
    return json.loads((WS / ('ui-%s.json' % code)).read_text(encoding='utf8'))


def check(code):
    """(missing, empty, stale, placeholder mismatches) of one overlay's "ui" section."""
    ui = overlay(code).get('ui', {})
    want = [s for s, _ in extract()]
    missing = [s for s in want if s not in ui]
    empty = [s for s in want if s in ui and not str(ui[s]).strip()]
    stale = [s for s in ui if s not in want]
    broken = [s for s in want if s in ui and placeholders(s) != placeholders(ui[s])]
    return missing, empty, stale, broken


if __name__ == '__main__':
    if '--check' in sys.argv:
        bad = 0
        for c in CODES:
            missing, empty, stale, broken = check(c)
            print('%s: %d strings, %d missing, %d empty, %d no longer in the code, %d with changed placeholders'
                  % (c, len(extract()), len(missing), len(empty), len(stale), len(broken)))
            for s in missing + empty + broken:
                print('   ', json.dumps(s, ensure_ascii=False))
            bad += len(missing) + len(empty) + len(broken)
        sys.exit(1 if bad else 0)
    json.dump([{'en': s, 'files': f} for s, f in extract()], sys.stdout, ensure_ascii=False, indent=1)
    print()
