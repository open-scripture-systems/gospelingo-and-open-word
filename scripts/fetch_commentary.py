"""Fetch the commentaries of the study workspace.

study-notes: the English Aquifer Open Study Notes, whole Bible, one JSON file a book (CC BY-SA 4.0, https://github.com/BibleAquifer/
AquiferOpenStudyNotes, at the revision below). Only when named:  python3 scripts/fetch_commentary.py study-notes

The others are public-domain works, New Testament only, one JSON file a chapter.

Source: the Free Use Bible API (https://bible.helloao.org, code MIT), which serves each of these under the
Creative Commons Public Domain Mark 1.0. The works themselves are out of copyright by age:
  jamieson-fausset-brown  Jamieson, Fausset and Brown, Commentary Critical and Explanatory on the Whole Bible (1871)
  adam-clarke             Adam Clarke, The Holy Bible ... with a Commentary and Critical Notes (1810 to 1826)
Files land in data/raw/commentary/<id>/<BOOK>/<chapter>.json (not committed). A file that is already there is
kept, so the script can be stopped and run again. It asks for one file at a time with a short pause.

    python3 scripts/fetch_commentary.py            # both
    python3 scripts/fetch_commentary.py adam-clarke
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "commentary"
API = "https://bible.helloao.org/api/c"
NOTES = "https://raw.githubusercontent.com/BibleAquifer/AquiferOpenStudyNotes/ca9c0ae60caf923e1ff403b837bd9565c470f19d/eng/json/%02d.content.json"
WORKS = ("jamieson-fausset-brown", "adam-clarke")
# USFM book ids as the API names them, with the number of chapters
NT = [("MAT", 28), ("MRK", 16), ("LUK", 24), ("JHN", 21), ("ACT", 28), ("ROM", 16), ("1CO", 16), ("2CO", 13),
      ("GAL", 6), ("EPH", 6), ("PHP", 4), ("COL", 4), ("1TH", 5), ("2TH", 3), ("1TI", 6), ("2TI", 4), ("TIT", 3),
      ("PHM", 1), ("HEB", 13), ("JAS", 5), ("1PE", 5), ("2PE", 3), ("1JN", 5), ("2JN", 1), ("3JN", 1), ("JUD", 1),
      ("REV", 22)]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "study-workspace-fetch"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def study_notes():
    (OUT / "study-notes").mkdir(parents=True, exist_ok=True)
    for n in range(1, 67):
        path = OUT / "study-notes" / ("%02d.content.json" % n)
        if not path.exists():
            path.write_bytes(get(NOTES % n))
            time.sleep(0.1)
    print("study-notes fetched, 66 books")


def main():
    if sys.argv[1:] == ["study-notes"]:
        return study_notes()
    works = sys.argv[1:] or WORKS
    for work in works:
        got = missing = 0
        (OUT / work).mkdir(parents=True, exist_ok=True)
        about = OUT / work / "about.json"
        if not about.exists():
            listing = json.loads(get("https://bible.helloao.org/api/available_commentaries.json"))
            about.write_bytes(json.dumps(next(c for c in listing["commentaries"] if c["id"] == work), indent=1).encode())
        for book, chapters in NT:
            for ch in range(1, chapters + 1):
                path = OUT / work / book / f"{ch}.json"
                if path.exists():
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    path.write_bytes(get(f"{API}/{work}/{book}/{ch}.json"))
                    got += 1
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        raise
                    missing += 1          # the commentary has nothing on this chapter
                time.sleep(0.1)
        print(work, "fetched", got, "no file for", missing)


if __name__ == "__main__":
    main()
