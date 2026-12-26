# The Open Concordance: the data and how to reuse it

Page: https://open-scripture-systems.github.io/words/ . One address for each word: `/words/G26`, `/words/H2617`.

A concordance for the Greek and Hebrew words of the Bible, with the words that stand for them in several languages. The files are
plain JSON on the same site. No key and no sign-in; another website may read them directly. Take a copy if you need them to stay the same.

## The files, under `/words/data/`

| File | What it holds |
|---|---|
| `index.json` | Every word: `["G26", "ἀγάπη", "agapē", "love", 116]` (Strong's number, word, Latin letters, English gloss, how often it stands in the text) |
| `G002.json` | The words G20 to G29 in full. The file name is the letter and the number divided by ten, in three digits: H2617 is in `H261.json` |
| `find-es.json` | An ordinary word of one language: `{"amor": {"G26": 107, "H160": 18}}`. Small letters, no accents |
| `forms-g.json`, `forms-h.json` | A Greek or Hebrew form as it stands in a verse, without accents or points, to its numbers |
| `about.json` | The books in order, and for each language: which Bible, how many links, and where that Bible counts verses in its own way |
| `LICENSE.txt` | Licence and credit for each part |

One word in full (shortened):

```json
{"id": "G26", "word": "ἀγάπη", "latin": "agapē", "gloss": "love", "count": 116, "senses": ["G0026"],
 "verses": ["Mat.24.12", "Luk.11.42"],
 "in": {"es": {"words": [["amor", 107]],
               "places": [[0, 0, [41, 45]], [1, 0, [123, 127]]]}}}
```

- `verses`: every verse with the word, by the numbers of the Greek or Hebrew text used here.
- `words`: the renderings, most used first, each with its count.
- `places`: `[verse, rendering, [start, end, start, end ...]]`. The first two are positions in `verses` and `words`, from 0. The
  last is where the word stands in the translated verse, in characters from 0. A fourth number is the verse number in that Bible, when it is another one.
- The verse texts are in `/workspace/data/t/<text>/<Book>/<chapter>.json`; `text` is in `about.json`.
- Numbers are plain Strong's numbers. STEPBible's extended numbers (H2617A, H2617B) are joined and kept in `senses`.

A flat table instead of JSON, one row a link: `python3 scripts/word_pages.py --table es > es.tsv`
(verse, Strong's number, word, place, verse of the original).

## Licence

Free to use, also in a paid app, with credit. The Greek and Hebrew part, Spanish, French and Japanese links: CC BY 4.0. English: public domain.
Chinese and Urdu: CC BY-SA 4.0, because those Bibles are; a changed version keeps that licence. The exact credit lines are in
[CONCORDANCE-LICENSE.txt](../data/text-links/CONCORDANCE-LICENSE.txt). The code is MIT.

## What is there, and what is missing (2026-12-26)

The Greek New Testament has 5,381 different words and the Hebrew Old Testament 8,502 (Strong's numbers).

| Language | Bible | Links | Greek words | Hebrew words | Missing |
|---|---|---|---|---|---|
| English | Berean Standard Bible | 372,850 | 5,331 | 8,361 | None |
| Japanese | 口語訳 | 94,901 | 5,366 | 0 | The whole Old Testament |
| Spanish | Palabra de Dios para ti | 173,399 | 2,280 | 4,281 | 12 chapters with no links: Genesis 2; Leviticus 1; Numbers 22; Song of Solomon 2, 4 to 8; Luke 9; Acts 18; 2 Corinthians 13 |
| Chinese | 当代译本 | 115,847 | 2,004 | 3,658 | 12 chapters with no links: Genesis 2; 2 Kings 24; 1 Chronicles 9; Song of Solomon 1, 5 to 8; Lamentations 1; Obadiah 1; Luke 9; 2 Corinthians 13 |
| French | Louis Segond 1910 | 193,548 | 2,310 | 4,539 | 33 chapters with no links: Genesis 29, 50; 1 Samuel 1; 2 Kings 5; 1 Chronicles 1; Ezra 7; Nehemiah 7; Isaiah 57, 59, 63; Ezekiel 21; Matthew 12, 16, 18, 23 to 24; Mark 1 to 2, 6; Luke 6, 9, 11, 13; John 4, 7, 12, 14; Acts 8 to 9; 2 Corinthians 13; Philippians 3; Revelation 2 to 3 |
| Urdu | Open Urdu Contemporary Version | 143,681 | 2,228 | 4,182 | 25 chapters with no links: Genesis 29; 1 Samuel 4, 7; 1 Kings 19; 2 Kings 24; Nehemiah 7; Song of Solomon 1, 5 to 8; Habakkuk 3; Haggai 1; Matthew 5; Mark 6; Luke 9; John 19; Acts 8 to 10, 12; 1 Corinthians 12; 2 Corinthians 13; 1 Timothy 6; Revelation 6 |

The English links come from the publisher's own translation tables. The Japanese ones are our alignment of the Kougo-yaku. The other four are
filtered machine links that hold content words only: small words such as "and" or "not" are mostly left out, and a link that was not sure enough is not there.
How they were made and measured: [data/text-links/README.md](../data/text-links/README.md). A verse with no link to a word is still listed under the word.

## Add a language

1. You need a Bible text you may publish, and its links to the Greek and Hebrew. Links in the form of
   [bcv-commons part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments) are read by `scripts/text_links.py`.
2. Add the text to the Study Workspace and put the links in `data/text-links/<text>.tsv`. A line is `Jhn.3.16`, a check code of the verse, and its links;
   `scripts/text_links.py` explains the form and writes the check code.
3. Add one row to `LANGUAGES` and one to `BIBLES` in `scripts/word_pages.py`, and its small words (of, the, to) to `SMALL` if the language has them.
4. Add its credit to `CONCORDANCE-LICENSE.txt`, build the site, and run `python3 -m unittest tests.test_word_pages`.

If you have such links and would rather not do these steps, open an issue with a link to the data and its licence:
https://github.com/open-scripture-systems/gospelingo-and-open-word/issues
