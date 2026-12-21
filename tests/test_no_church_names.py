"""Open Scripture Systems is its own organization, with no tie to any church (Kentaro, 2026-12-10). No file in this
repository may name or imply one: not the pages, not the drafts, not the research notes. Bible references such as
"Acts 2:4" are fine; only church and network names are refused. tests/test_site.py checks the built pages too.

Exception for the Join page example link only (Kentaro, 2026-12-14: 'we're just giving an example'): the sixth line of
what we believe may name the Acts2 Network Way of Life and link to acts2.network/way-of-life, in frontends/home/join.html
and in that one sentence of each strings file. Every other church name, and that name anywhere else, is still refused."""
import os, re, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = re.compile(r'acts ?2 (?:network|berkeley|church)|\bacts2\b|gracepoint|serves? at a church in|a church in berkeley', re.I)
SKIP = ('tests/',)  # the guards themselves spell the names out
EXAMPLE_FILES = re.compile(r'^frontends/(home/join\.html|i18n/[a-z-]+\.json)$')
EXAMPLE = 'Acts2 Network Way of Life'  # the English sentence of the example, which is also the key in each strings file


def allowed(f, line):
    """True for the one example the Join page may give (see the docstring above)."""
    return bool(EXAMPLE_FILES.match(f)) and (EXAMPLE in line or 'acts2.network/way-of-life' in line)


class NoChurchNamesTests(unittest.TestCase):
    def test_no_file_in_the_repository_names_a_church(self):
        files = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, text=True).stdout.split('\0')
        hits = []
        for f in files:
            if not f or f.startswith(SKIP):
                continue
            p = os.path.join(ROOT, f)
            try:
                with open(p, encoding='utf8') as fh:
                    text = fh.read()
            except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
                continue  # binary files and files removed in the working tree
            for m in NAMES.finditer(text):
                line = text[text.rfind('\n', 0, m.start()) + 1:text.find('\n', m.end()) % (len(text) + 1)]
                if allowed(f, line):
                    continue
                hits.append('%s: %s' % (f, text[max(0, m.start() - 30):m.end() + 30].replace('\n', ' ')))
        self.assertEqual(hits, [])


if __name__ == '__main__':
    unittest.main()
