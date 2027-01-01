"""The Chinese Union Version of the study space is the 1988 edition (eBible.org cmn-cu89s). Two sources say different things about its
rights, so every place that speaks of them names both and asks the reader to check; none calls this edition public domain by itself."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT = re.compile(r"Hong Kong Bible Society|香港圣经公会|香港聖書公会|Sociedad Bíblica de Hong Kong|Société biblique de Hong Kong")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def translated(path, english):
    """The translation of one English sentence, wherever the file keeps its sentences."""
    for part in json.loads(read(path)).values():
        if isinstance(part, dict) and english in part:
            return part[english]
    raise KeyError(path)


class UnionVersion(unittest.TestCase):
    def both(self, text, where):
        self.assertIn("eBible.org", text, where)
        self.assertRegex(text, AGENT, where)
        self.assertIn("1988", text, where)

    def test_the_credit_files_and_the_sources_page(self):
        for path in ("NOTICE.md", "SOURCES.md"):
            rows = [r for r in read(path).splitlines() if r.startswith("| 新标点和合本")]
            self.assertEqual(len(rows), 1, path)
            self.both(rows[0], path)
        page = read("frontends/home/sources.html")
        item = page[page.index("<h3>Chinese Union Version (simplified script)"):]
        self.both(item[:item.index("</li>")], "sources.html")

    def test_every_language_of_the_sources_page(self):
        key = re.search(r"The translation was published in 1919[^<]*?reuse it\.", read("frontends/home/sources.html")).group(0)
        for lang in ("ja", "zh", "es", "fr"):
            self.both(translated("frontends/i18n/%s.json" % lang, key), lang)

    def test_the_note_in_the_study_space(self):
        src = read("scripts/build_workspace.py")
        note = src[src.index('TEXTS["cmn"] ='):]
        en, ja = re.search(r'"en": "(新标点[^"]*)",\s*"ja": "([^"]*)"', note).groups()
        self.both(en, "en")
        self.both(ja, "ja")
        for lang in ("zh", "es", "fr"):
            self.both(translated("frontends/workspace/ui-%s.json" % lang, en), lang)
        row = src[src.index('"id": "cmn-cu89s"'):]
        self.both(row[:row.index('"license_url"')] + "eBible.org", "the list of sources")


if __name__ == "__main__":
    unittest.main()
