# Gospelingo and Open Word

The public source of two free Bible tools from Open Scripture Systems:

- Gospelingo, a web app for learning to read, speak and help translate Scripture in a new language: https://open-scripture-systems.github.io/learn/ (code in `frontends/learn`, `scripts/learn_pack.py`)
  Japanese is the first course. Urdu, Spanish and Mandarin Chinese are machine drafts that no native speaker has checked yet; each says so on every screen and has a page for a native speaker to review it (`/learn/check/?course=es`, `?course=zh`, `?course=ur`).
- Open Word, a Bible study space that puts the Japanese Bible beside the Greek and Hebrew, built only from open data: https://open-scripture-systems.github.io/workspace/

The two share one build, design system and data, so they live in one repository. The site at https://open-scripture-systems.github.io/ is built from this code; day-to-day work happens in a private working copy and is published here from its main branch.

Code: MIT (LICENSE). Data keeps its own licences, listed in NOTICE.md. Corrections and feedback on anything here are always welcome: open an issue.

Both are beta products. Open Word is not affiliated with Logos Bible Software or Faithlife.

## 日本語

# ゴスペリンゴとみんなのみことば（Open Word）

どちらもベータ版のプロダクトです。みんなのみことばは、Logos Bible Software、Faithlife とは関係ありません。

---

# Gospelingo and Open Logos: the source

The source of Open Logos (みことば工房) and Gospelingo, https://open-scripture-systems.github.io/ . The site was called Open Word Study until 2026-11-18, and this code lived in a private workshop repository of that name until 2026-12-09; this public repository is now the only source.

Free, open tools for the Greek New Testament: word study, translation wheel, grammar highlighting, passage guide, verse finder and factbook. It started as a word study with a translation wheel
that shows how each occurrence of a word is rendered across several open English translations.

It is built only from open data and an original design. It is a study aid and a work in progress; it is
not a replacement for paid tools such as Logos, and it does not try to copy them.

## How it works: diagrams, code, a sample, research

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): three diagrams, the whole system, the translation system (MTS) and the benchmark (BB)
- [docs/REUSE.md](docs/REUSE.md): take only the part you need, and what to use instead of ours
- [docs/CODE-TOUR.md](docs/CODE-TOUR.md): which module does what, and where to start reading
- [docs/SAMPLE-MACHINE-TRANSLATION.md](docs/SAMPLE-MACHINE-TRANSLATION.md): one machine draft, John 3:14-21 in Nagoya speech, labelled as a draft
- [docs/RESEARCH.md](docs/RESEARCH.md): what was researched for MTS and BB, with links, and what is still open

## Run it

    scripts/fetch_data.sh                       # downloads the open sources (about 120 MB), builds data/ows.sqlite
    python3 -m unittest discover -s tests       # demo cases, counts checked against STEPBible
    PYTHONPATH=src python3 -m ows.server 8765   # JSON API on 127.0.0.1

Endpoints: `/api/guide/Jhn.1.1-18`, `/api/passage/Mat.5.1-7.29?mood=imperative`, `/api/lemma/G4637`, `/api/concordance/G1343?book=Mat`, `/api/wheel/G4637?versions=BSB,ULT,UST,TAGNT`,
`/api/verse/Jhn/1/14`, `/api/sources`.

## Demo cases

- σκηνόω (skenoo, G4637, "to tent, dwell"): 5 NT occurrences (John 1:14; Rev 7:15, 12:12, 13:6, 21:3).
  In the BSB and the ULT most of them are rendered "dwell".
- δικαιοσύνη (dikaiosyne, G1343): 92 in the NT, 7 in Matthew. δίκαιος (dikaios, G1342): 79 in the NT, 17 in Matthew.

Counts are NA28 words as tagged in STEPBible TAGNT. Some words are not aligned in every translation
(the ULT and UST follow the UGNT text, and Strong's numbering differs in places); the wheel reports
those as "unaligned" instead of hiding them.

## Study workspace (local draft, not published)

A Logos-style workspace over one shared data layer: tiles of tabs, a left rail, a command box, and Japanese and
English side by side. It covers all 27 New Testament books: the SBLGNT with STEPBible lemma, Strong's number and
morphology under each word, the 1954 Kougo-yaku with furigana, and the BSB. Click a Greek word to open Word Study.
The command box takes "John 3:16", "ヨハネ 3:16", "第一コリント 13:4", a Strong's number or a word.
Word Study docks the rings (one ring a translation: TAGNT gloss, UST, ULT, BSB) and the Word Wheel's ledger of every
occurrence, for the whole New Testament or one book; it needs data/ows.sqlite (scripts/fetch_data.sh) for the rings.
The parallel panel sets 口語訳, 電網聖書, フリーダム・バイブル (Freedom Bible, a public domain draft, no word alignment), 文語訳, BSB, WEB and KJV side by side with differences marked. The lexicon panel shows
Abbott-Smith (1922) for the word in view, and the commentary panel Jamieson-Fausset-Brown (1871) or Adam Clarke for
the verse in view. All of it needs scripts/fetch_data.sh once.

    python3 scripts/pack_preview.py   # a private preview: John only, four data packs, no alignment data at all (preview/)

    scripts/workspace.sh        # builds frontends/workspace/data, serves http://127.0.0.1:8777/
    python3 -m unittest tests.test_workspace

The page is checked at phone widths (tabs in two stacked tiles, the rail as a drawer), in dark mode and with axe-core.
The older tests in tests/ need `scripts/fetch_data.sh` first (it builds data/ows.sqlite); without it they fail, not skip.

The Kougo-yaku alignment and Japanese concordance are a machine draft that no person has checked. They load only
behind the "Unverified alignment" switch, which is off on every page load. Do not publish or deploy this folder
with frontends/workspace/data in it. Sources and licences: SOURCES.md.

## Gospel lessons in other languages

Gospel Japanese is a lesson pack in a player that works for any language. The guide for
volunteers is the page /lessons/ (frontends/home/lessons.html); lessons/README.md explains the file, and lessons/template is the
pack to copy.

    python3 scripts/check_lessons.py lessons/gospel-mylanguage/pack.json   # says in plain words what to fix

## Data and licences

See NOTICE.md. The downloaded data and the built database are not committed.

## The tools

Public site since 2026-11-07: https://open-scripture-systems.github.io/ (built by scripts/build_site.py into site/, published from the open-scripture-systems/open-scripture-systems.github.io repo; the earlier addresses under vadneyk.github.io only redirect). On the site, Grammar Lens and Passage Workbench open any New Testament chapter, Passage Companion any chapter of the Bible, and every verse reference opens the Interlinear Reader. The claude.ai pages below are the earlier private single-file builds.

| Tool | What it helps you see | Page |
|---|---|---|
| Home | Every tool in one place | https://claude.ai/artifact/DZQMQSyLy6Uje84AqijuJT |
| Greek Word Study | Any NT word: where, forms, renderings, words translated the same way | https://claude.ai/artifact/XTrBBYGzKywuQwd5xshDU4 |
| Hebrew Word Study | The same for every OT word (TAHOT, BSB) | https://claude.ai/artifact/N7yjH4Rbx35e9ZV1sufgv2 |
| Word Wheel | One word, every occurrence, a ring per translation (plus 8 design studies) | https://claude.ai/artifact/XR9MCnaRK3GbQa27DxU6c5 |
| Compare Translations | BSB, ULT and UST side by side for a New Testament verse, differences traced through the Greek (site only) | https://open-scripture-systems.github.io/compare/ |
| Interlinear Reader | English first, the Greek or Hebrew word under each word, all 66 books (site only) | https://open-scripture-systems.github.io/reader/ |
| Passage Companion | Cross references, translation notes, people and places for a passage | https://claude.ai/artifact/3FA5TqMvivFDkB7iEaAiFD |
| Passage Workbench | Word by word: rare and repeated words, where Greek editions differ | https://claude.ai/artifact/Sa7v75WN1EfVS7wZkeCEVp |
| Grammar Lens | Color commands, aorists or one word through a passage | https://claude.ai/artifact/SUmSbQ8Egvny9JbwyHwNck |
| Verse Finder | Verses meeting several conditions: words, people, places, grammar | https://claude.ai/artifact/XeddsR4NtNhiVW4j2Xvbww |
| Factbook | NT people, places and things, with every mention and their Greek names | https://claude.ai/artifact/B9YXty85PkdBk2zwY6mVeT |

All design-study variants of the wheel are listed in frontends/ARTIFACTS.md.

## Rebuilding the pages

    PYTHONPATH=src python3 -m ows.build
    for s in export_demo export_passages export_guides export_lexicon export_hlexicon export_ubs export_factbook export_browser export_passage_guides export_reader export_compare export_lens export_workbench export_companion; do python3 scripts/$s.py; done
    python3 scripts/build_pages.py
    python3 scripts/build_variants.py && mv frontends/wheel/dist/base.html frontends/wheel/dist/index.html

Pages are single self-contained HTML files with the data inlined. Keep each under about 4.5 MB (larger uploads
time out); the Hebrew lexicon uses a compact encoding for that reason.

## Checks

- `python3 -m unittest discover -s tests`: 92 tests, counts checked against STEPBible TAGNT and TAHOT.
- Every page was checked at 375 px and in dark mode, and with axe (WCAG 2 A and AA): 0 violations on 2026-11-07.
- How we build, and what every pull request answers: [docs/REDEMPTIVE-DESIGN.md](docs/REDEMPTIVE-DESIGN.md) (serve the
  person, rest without shame, true words, data stewardship, accessibility). `tests/test_redemptive_design.py` checks the
  parts a script can: no streak or guilt copy, no notification prompts, no trackers or outside scripts, alt text, and
  reduced motion.

## The public site, one navigation, and links that never die

    make check      tests, then every permanent link on the live site (links.json, docs/LINKS.md)
    make preview    the whole site on this Mac at http://127.0.0.1:8778/ (workspace included, feedback button in preview mode)
    make ui-check   the group's pages on that preview, English and Japanese, nine widths: cut or wrapped labels, covered text
    make ship-dry   rehearse a release: build, test, lay the new parts over a fresh copy of the live site, push nothing
    make stage      the same build and overlay, pushed to staging, then every permanent link and the layout check there
    make ship       the only way to release; refuses without OWS_SHIP=yes, and unless this commit is what is on staging

### Release process: main, staging, production

- **main is the one line.** Every change comes in as a pull request into main, is reviewed, fixed and merged. The live
  site is built only from main. (Until 2026-11-25 releases were built from stacked feature branches and main lagged
  behind; main was fast-forwarded to the released line, f21bbb4, that day.)
- **Staging** is https://open-scripture-systems.github.io/staging/ (repo open-scripture-systems/staging, GitHub Pages,
  free, public). `make stage` builds main exactly as a release would, lays it over a fresh copy of the live site, marks
  every page noindex with a red STAGING bar, force-pushes one commit, waits for Pages, checks every permanent link with
  `check_links.py --site`, then runs the layout check (`scripts/stage_layout.py`: nine widths, English and Japanese).
  Staging is public, so it follows the same content rules as the live site: no copyrighted text, never a `--preview` or
  `--with` build that a release would not make. Don't submit the feedback button or the interest form there: staging
  is wired to the real endpoints.
- **Interest form** (2026-12-28): /join/#form asks for a name, an email address, what a person would like to do and why, and
  who they know here or how they found us.
  The answers go as one note, first line "Interest form", to the store of the Feedback button (`site_parts.interest_form`).
  There is no open internship. The long application page of before 2026-12-23 is in git (commit "Join page: no applications
  for now, ask for feedback" removed it); its permanent address /join/apply/ leads to the form.
- **Production** is one tap from Kentaro after he has seen the staging link and the checks. Then
  `OWS_SHIP=yes make ship` (with the same OWS_* flags as the stage run). The release refuses if the tree is dirty, if
  HEAD is not the commit last staged from this checkout, or if the flags differ; it checks every permanent link live
  and rolls back on failure.

The Study Workspace is a folder of the same site (workspace/). Every tool page links to it and its rail lists every
tool. A release lays the new parts over the live site (scripts/site_overlay.py) and leaves the live tool pages and
their data as they are. The commentaries are left out of the public workspace until their printing is traced, and the
machine alignment goes in only with OWS_DRAFT=1, where the page starts with the draft banner showing.

