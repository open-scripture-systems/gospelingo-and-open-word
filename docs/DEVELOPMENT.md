# Build it and test it

You need Python 3 and about 120 MB of downloads. The downloaded data and the built database are not in git.

## First time

    scripts/fetch_data.sh                       # downloads the open sources (about 120 MB), builds data/ows.sqlite
    python3 -m unittest discover -s tests       # demo cases, counts checked against STEPBible
    PYTHONPATH=src python3 -m ows.server 8765   # JSON API on 127.0.0.1

Endpoints: `/api/guide/Jhn.1.1-18`, `/api/passage/Mat.5.1-7.29?mood=imperative`, `/api/lemma/G4637`, `/api/concordance/G1343?book=Mat`, `/api/wheel/G4637?versions=BSB,ULT,UST,TAGNT`,
`/api/verse/Jhn/1/14`, `/api/sources`.

Without the data most tests fail: they count words in it.

## Work on the pages

    make pages preview          # the whole site on your computer: http://127.0.0.1:8778/
    scripts/workspace.sh        # only Open Word: http://127.0.0.1:8777/
    make check                  # every test, the design rules and the permanent links

## Rebuild the data of the study tools

    PYTHONPATH=src python3 -m ows.build
    for s in export_demo export_passages export_guides export_lexicon export_hlexicon export_ubs export_factbook export_browser export_passage_guides export_reader export_compare export_lens export_workbench export_companion; do python3 scripts/$s.py; done
    python3 scripts/build_pages.py
    python3 scripts/build_variants.py && mv frontends/wheel/dist/base.html frontends/wheel/dist/index.html

Pages are single self-contained HTML files with the data inlined. Keep each under about 4.5 MB (larger uploads
time out); the Hebrew lexicon uses a compact encoding for that reason.

## Two words the tests know

- σκηνόω (skenoo, G4637, "to tent, dwell"): 5 NT occurrences (John 1:14; Rev 7:15, 12:12, 13:6, 21:3).
  In the BSB and the ULT most of them are rendered "dwell".
- δικαιοσύνη (dikaiosyne, G1343): 92 in the NT, 7 in Matthew. δίκαιος (dikaios, G1342): 79 in the NT, 17 in Matthew.

Counts are NA28 words as tagged in STEPBible TAGNT. Some words are not aligned in every translation
(the ULT and UST follow the UGNT text, and Strong's numbering differs in places); the wheel reports
those as "unaligned" instead of hiding them.

## What every pull request answers

[REDEMPTIVE-DESIGN.md](REDEMPTIVE-DESIGN.md): serve the person, rest without shame, true words, care with data, accessibility.
`tests/test_redemptive_design.py` checks what a script can: no streaks or guilt, no notification prompts, no trackers, alt text and
reduced motion. The look of the pages: [design/README.md](../design/README.md). How a change goes live: [RELEASE.md](RELEASE.md).
