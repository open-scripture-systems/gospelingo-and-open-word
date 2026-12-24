# numbers-names

Checks a Bible translation against the Greek New Testament for two things a script can find: **a number or a name that the
Greek verse has and the translation lost, and one that the translation added.** Forty days that became three, a missing
Galilee, a Moses who is not in the verse. Each finding is a question for a person, never a verdict.

- Python 3.9 or later, standard library only. No other part of this repository is needed.
- Japanese translations work now: kanji numerals (十四万四千), digits, counting words, katakana names.
- For any other language the Greek half works (`greek_numbers`, `greek_names`: what each verse states). You write the half that
  reads your language.
- New Testament only.

## Install

    pip install "numbers-names @ git+https://github.com/open-scripture-systems/gospelingo-and-open-word#subdirectory=packages/numbers-names"

It is not on PyPI. Or copy the folder `src/numbers_names` into your project, with `LICENSE`.

## Example

```python
from numbers_names import check_verse, load_names

# Mark 1:13, "he was in the wilderness forty days", shortened: the Greek words with their Strong's numbers
greek = [{'strong': 'G2048', 'greek': 'ἐρήμῳ'}, {'strong': 'G5062', 'greek': 'τεσσεράκοντα'}, {'strong': 'G2250', 'greek': 'ἡμέρας'}]
names = load_names('ja')

for draft in ('荒れ野に四十日いた。', '荒れ野に三日いた。'):
    findings, counts = check_verse(greek, draft, names)
    print(draft, counts['numbers_found_in_draft'], 'of', counts['numbers_in_greek'])
    for f in findings:
        print(' ', f['what'], f['category'] + ':', f['problem'])
```

prints

```
荒れ野に四十日いた。 1 of 1
荒れ野に三日いた。 0 of 1
  missing number: the Greek has the cardinal 40 (τεσσεράκοντα); the draft does not write it
  added number: the draft writes 3, which the Greek of this verse does not have
```

## A whole translation

Download the two TAGNT files (Greek New Testament with Strong's numbers, CC BY 4.0) from
[STEPBible-Data](https://github.com/STEPBible/STEPBible-Data), and write your text as one verse a line: `Jhn.3.16`, a tab, the verse.

    python3 -m numbers_names check --tagnt TAGNT*.txt --text verses.tsv > questions.tsv

## The interface

| Name | What it does |
|---|---|
| `check_verse(words, text, names, near=(), ignore=())` | `(findings, counts)` for one verse. `near`: Strong's numbers of the verses next to it, whose names may stand here. `ignore`: words with a numeral that mean something else |
| `greek_numbers(words)` | the numbers a Greek verse states: value, parts, cardinal or ordinal, "about" |
| `greek_names(words)` | the people, places and peoples it names |
| `japanese_numbers(text)` | every number written in a Japanese text: `[(value, words)]` |
| `load_names('ja')` or `load_names('mine.json')` | the names to look for. Copy `ja-names.json` to make your own table |
| `read_tagnt(paths, edition='NA28')` | `{'Jhn.3.16': [words]}` from the TAGNT files |

A word is a dict with `strong` and, for names, TAGNT's `morph`. These names stay as they are within 0.x; anything else may change.

## How good is it?

Run on 2026-12-23 over the New Testament of the Kougo-yaku (口語訳, 1954), a finished translation made by people: 7,930 verses, 1,078 numbers
in the Greek, 991 of them found. It asked 160 questions about numbers, in 114 verses. We read some of them, not all, and those were
fair translation rather than mistakes: hours told by the modern clock (the ninth hour, 三時), "two hands" as 両手, "the second" as あと.
Nobody has measured how many real mistakes it misses.

Known limits:

- The names table has 33 names. A name it lacks is reported as `no-form`: not looked for. Forms are those of the Freedom Bible, so a
  text that writes マリヤ for マリア needs its own table.
- Japanese often says the name where the Greek says "he". Such a name is reported as `added` (イエス, 583 times in the Kougo-yaku).
- Number words that stand side by side are added up, which is wrong in Mark 4:8 (thirty, sixty, a hundred) and Acts 1:24 (of these two, one).
- TAGNT gives δεκαοκτώ (eighteen) the Strong's number of ten, so it is read as ten.
- The list of Japanese words whose numeral is no number (十字架, 万物) is short, and no speaker has checked it.

## Where it comes from, and what else there is

The checks are those of [Aquilla](https://github.com/genesis-ai-dev/aquilla) (Frontier R&D, MIT), ported from TypeScript to Python and
keyed by Strong's number; the Japanese half and the search for added numbers are ours. If you want a whole translation workspace, use Aquilla.
For other checks: [Greek Room](https://github.com/BibleNLP/greek-room) (`pip install greekroom`: characters, repeated words, versification) and
[bible-checker](https://github.com/DanielC-N/bible-checker) (npm: compares the numbers of two translations, punctuation, missing verses).

## Licence

Code: MIT, © Kentaro Vadney and, for the ported checks, © Frontier R&D. Keep both lines ([LICENSE](LICENSE)).
Data: `ja-names.json` uses STEPBible TAGNT, Tyndale House Cambridge, **CC BY 4.0**: credit them if you share it. Its Japanese forms are
from the Freedom Bible, public domain. The two sample verses in `tests/` are TAGNT too.

## Tests

    PYTHONPATH=src python3 -m unittest discover -s tests
