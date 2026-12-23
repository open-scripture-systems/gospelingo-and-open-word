# A partial Strong's concordance for the learning app

`strongs.tsv` holds, for every Strong's number in the 21 verses of the five Reading units of Gospelingo (/learn/), the
word or words each Bible of the app uses for it. It is made for the verse units of any pair of languages
(scripts/learn_pairs.py): where both languages of a pair have a word for a number in a verse, the app teaches that word,
with the learner's own Bible's word as its meaning. It is partial on purpose: only the verses the units use.

English and Spanish come from texts tagged with Strong's numbers. Japanese, Chinese and Urdu come from a statistical word
alignment of the whole Greek New Testament to each Bible (eflomal), kept only where the aligner is sure enough by a
threshold measured on Japanese, and checked against open lexicons. The method, its sources and its numbers are in
[research/concordance-alignment-method.md](../../research/concordance-alignment-method.md).

## Files

| File | What it holds | Made by |
|---|---|---|
| strongs.tsv | One row per verse and Strong's number, every language side by side, with the source and confidence of each aligned cell | `python3 scripts/learn_pairs.py --refresh` |
| aligned.tsv | The Japanese, Chinese and Urdu words from the alignment: ref, strong, lang, text (jpnm, cmn-ccb, urdoucv), form, source, confidence, check | `scripts/concordance_align.py rows` |
| kougo.tsv | The Kougo-yaku (口語訳 1954) words for the same rows, read from the repo's Kougo-yaku alignment (data/kougo-align). A record and a check: the app shows the Freedom Bible, not the Kougo-yaku | `scripts/concordance_align.py rows` |
| quality.json | The aligner measured against the Kougo-yaku alignment at every threshold, and the threshold chosen | `scripts/concordance_align.py evaluate` |
| spot-check.tsv | 30 Chinese and 30 Urdu rows drawn with a fixed seed (20261210), the script's lexicon checks and a reader's verdict | `scripts/concordance_align.py rows`, verdicts written by the reader |
| rejected.tsv | Cells a reader judged wrong; they are left empty | the reader |

## Columns of strongs.tsv

| Column | What it holds | Source | Licence |
|---|---|---|---|
| ref | The verse, as the app names it (Gen.1.1, Jhn.3.16) | | |
| strong | The Strong's number, G for Greek and H for Hebrew | Berean interlinear tables; the Palabra de Dios para ti file | |
| original | The Greek or Hebrew word (Nestle base Greek, Westminster Leningrad Codex Hebrew) | Berean interlinear tables, https://berean.bible (data/raw/bsb.tsv) | Public domain |
| en | The Berean Standard Bible words for that number, " \| " between renderings | Berean interlinear tables, BSB version column | Public domain |
| es | The Palabra de Dios para ti words tagged with that number; words next to each other with one number are one rendering | eBible.org spapddpt USFM (\w word\|strong="G1"\w* tags), https://ebible.org/spapddpt/copr.htm | CC BY 4.0, copyright © 2020 Asociacion Biblica Latinoamericana |
| ja | The Freedom Bible (フリーダム・バイブル, eBible.org jpnm) words the aligner links to that number | aligned.tsv | Public domain (the Freedom Bible) |
| zh | The Open Chinese Contemporary Bible (simplified, eBible.org cmncbs) words the aligner links to that number | aligned.tsv | CC BY-SA 4.0, Biblica, Inc. |
| ur | The Open Urdu Contemporary Version (eBible.org urdoucv) words the aligner links to that number | aligned.tsv | CC BY-SA 4.0, Biblica, Inc. |
| en_source, es_source | `berean-tables` and `pdt-tags`: tagged in the source text | | |
| ja_source, zh_source, ur_source | `eflomal+check`: the aligner's link, confirmed by an independent check (the Kougo-yaku alignment for Japanese; CC-CEDICT or the MACULA Cherith Chinese gloss for Chinese; English Wiktionary for Urdu). `eflomal`: the aligner's link above the threshold, not confirmed by a check (which does not mean wrong) | | |
| ja_confidence, zh_confidence, ur_confidence | The share of the 40 eflomal runs (20 each direction) that make the link; for several words, the lowest | | |
| ja_kougo | The Kougo-yaku words from kougo.tsv | data/kougo-align (STEPBible TAGNT CC BY 4.0, Kougo-yaku public domain) | Public domain |

No row is made by a person. No cell is filled by guess: an empty cell means the aligner was not sure enough, the number is a
grammar word, or the verse is in the Old Testament.

The file is shared under CC BY-SA 4.0, since it holds words of these Bibles. Credit the Berean Standard Bible (public
domain); "The Holy Bible in Spanish, Palabra de Dios para ti translation, copyright © 2020 Asociacion Biblica
Latinoamericana", which does not necessarily endorse this file; the Freedom Bible (eBible.org jpnm, public domain); and
Biblica's two texts as Biblica asks:

- Biblica® Open Chinese Contemporary Bible™ (Simplified Script) Copyright © 1979, 2005, 2007, 2011, 2022 by Biblica, Inc.
- Biblica® Open Urdu Contemporary Version™ Copyright © 1999, 2005, 2022, 2024 by Biblica, Inc.
- "Biblica" is a trademark registered in the United States Patent and Trademark Office by Biblica, Inc. Used with
  permission. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible.
- Changes made here, which are ours and not Biblica's: single words and short runs of each verse are listed against
  Strong's numbers by a machine alignment. No word is changed. This file is not a product of Biblica, which does not
  necessarily endorse it.

## How it was built

1. `python3 scripts/concordance_align.py corpus` writes the 27 books of the Greek New Testament as Strong's numbers
   (STEPBible TAGNT, the same Greek words and order as the Kougo-yaku alignment) beside each target Bible, verse by verse:
   the Kougo-yaku, the Freedom Bible, the Open Chinese Contemporary Bible and the Open Urdu Contemporary Version (about
   7,900 verses each). Japanese is cut into words with fugashi and unidic-lite, Chinese with jieba, Urdu at spaces with its
   short-vowel marks set aside for the aligner (the words written to the file keep them).
2. `align` runs eflomal (model 3) 20 times in each direction. A link's confidence is the share of the 40 runs that make it.
3. `evaluate` scores the Kougo-yaku run against the repo's Kougo-yaku alignment for every verse and number and chooses the
   threshold (below).
4. `rows` keeps, for each unit verse and number, the words linked at or above the threshold, joined into one run where they
   stand next to each other (and for Japanese grown to the whole verb with its auxiliaries, as the Kougo-yaku guidelines cut
   a run). It leaves out grammar words, words linked only to a particle or postposition, and cells in rejected.tsv, and it
   checks that every unit verse is the verse the app shows (frontends/learn/pair-verses.json).
5. `python3 scripts/learn_pairs.py --refresh` folds aligned.tsv and kougo.tsv into strongs.tsv.

## Accuracy

Measured on the Kougo-yaku, the only Japanese Bible in the repo with a word alignment to Greek, over 7,951 verses:

| Threshold | Precision, content words | Recall, content words |
|---|---|---|
| 0.50 | 89.7% | 81.2% |
| 0.70 | 94.6% | 75.4% |
| **0.75 (chosen)** | **95.3% (95% interval 95.1 to 95.5)** | **73.7%** |
| 0.90 | 97.6% | 66.7% |
| 1.00 | 98.8% | 55.8% |

The threshold is the lowest at which the lower end of the 95% interval reaches 95%. A row counts as right when at least
half of the characters the aligner gives fall inside the reference run for that number. Grammar words reach only 84.5% at
the same threshold, so they are left empty.

What the number means: it is agreement with the Kougo-yaku alignment, which is itself a machine draft (written by a
language model to research/kougo-alignment-guidelines.md, given a second machine read on 2026-12-09). No link of it has a
human verdict yet: 0 links are human-checked. So 95.3% is the aligner's agreement with the best reference the repo has, not
a precision checked by people.

Spot-check of 30 Chinese and 30 Urdu rows (spot-check.tsv), read by K20 M4 Pro, a language model, not a person:

| | Right | Partial | Wrong | Confirmed by a lexicon script |
|---|---|---|---|---|
| zh | 29 | 0 | 1 | 26 of 30 (CC-CEDICT or MACULA Cherith gloss) |
| ur | 26 | 3 | 1 | 18 of 30 (English Wiktionary) |

The two wrong rows and two more seen while reading the rows are in rejected.tsv and left empty. "Partial" is a noun part
of a verb phrase (ایمان of ایمان لایٔے, believes).

## Coverage (2026-12-10)

227 rows (a verse and a number) in 21 verses.

| Language | Rows with a word | Source |
|---|---|---|
| en | 214 | Berean interlinear tables |
| es | 153 | Palabra de Dios para ti Strong's tags |
| ja | 83 | eflomal on the Freedom Bible; 66 confirmed by the Kougo-yaku alignment |
| zh | 66 | eflomal on the Open Chinese Contemporary Bible; 60 confirmed by CC-CEDICT or the MACULA Cherith gloss |
| ur | 81 | eflomal on the Open Urdu Contemporary Version; 51 confirmed by English Wiktionary |

Of the 97 New Testament rows that are not grammar words, Japanese fills 83, Chinese 66 and Urdu 81.

## Gaps

- Old Testament: Genesis 1:1 and Psalm 23:1 to 4 (43 rows) have no Japanese, Chinese or Urdu, because only the New
  Testament was aligned. The repo has no Hebrew alignment to measure an Old Testament run against.
- Grammar words (articles, conjunctions, prepositions, pronouns, particles: STOP in learn_pairs.py): left empty in Japanese,
  Chinese and Urdu, since they fall below the precision bar. The app does not teach them.
- Chinese has the most gaps (31 of 97 content rows). Not measured, a likely cause: the Chinese text has fewer words per
  verse than the Greek (142,845 against about 140,000 Greek words, where Japanese has 240,000 morphemes), so one Chinese
  word often answers to two Greek words and the runs disagree on which one.
- A form can be part of a phrase: a noun part of an Urdu verb phrase, a Chinese word inside a longer phrase. The app shows
  the form only where it stands in the verse.
- eflomal is a sampler with no fixed seed: a rerun can move a few cells that sit near the threshold. Two batches of 10
  runs agreed on 229 of 239 cells, and a batch of 10 with the final 20 runs on 230 of 237: cells appeared or went, or a
  second rendering was added; no cell changed to a different word.
- Spanish: the Palabra de Dios para ti tags most words, not all (for example amó in John 3:16, and the divine names in
  \nd); untagged words are gaps.
- English: a few Hebrew and Greek words have no BSB rendering of their own in the tables.
- Not used, by the repo's rules: STEPANO, MACULA's Louw-Nida fields.

To add a language or verse, run the four steps of scripts/concordance_align.py, keep this table and NOTICE.md up to date,
and never fill a cell by guess.

## Word links from bcv-commons (anaf-links.json), since 2026-12-15

`anaf-links.json` holds, for each of the 21 unit verses and each Bible of the app (English BSB, Japanese Freedom Bible,
Spanish Palabra de Dios para ti, Chinese Open Contemporary Bible simplified, Urdu Open Contemporary Version), the words
anaf links to each Greek and Hebrew word, read from [bcv-commons part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments)
(CC BY 4.0, attribution bcv-commons; source analysis MACULA Greek and Hebrew, Clear Bible, CC BY 4.0) at a pinned revision.
Every Bible is linked to the same original words, so two Bibles are linked to each other through them: that is how every
pair of languages gets a word-for-word breakdown, and how Old Testament verses get words, which the eflomal concordance
above does not cover.

How it is read (`scripts/anaf_links.py`, written from the dataset card; no code of anaf, MIT since 2026-12-16, is used):
- a source word's target words are the links of the part that carries its lexeme (the card's `stem` fold rule);
- positions count the verse's words as bcv_tokenize.py v3 cuts them (CC0, downloaded with the data);
- Strong's numbers are anaf's lexemes written as the app writes them (`0430` and `1254a` become H430 and H1254).

Same text checks, made on 2026-12-15 before any position was used:
- anaf's chapter fingerprint (its fingerprint v1, through the CC0 tokenizer) of every chapter the units use (Gen 1, Psa 23,
  Mat 6 and 28, Jhn 1 and 3, Rom 6) equals the fingerprint of the app's own text, for the Freedom Bible, Palabra de Dios
  para ti, the Open Chinese Contemporary Bible and the Open Urdu Contemporary Version, with one exception: Chinese John 3
  differs, at verse 23 only (checked verse by verse against bible.helloao.org, the copy anaf read); 3:16 and 3:17 are the same.
- The Berean Standard Bible: every unit verse of the app has the same words as bible.helloao.org's copy, whose chapter
  fingerprints are anaf's, except Psalm 23: the app keeps the heading "A Psalm of David" in verse 1, anaf's copy does not
  (with it taken off, the fingerprint is anaf's). Those four words are counted before anaf's positions (`LEAD` in the script).
- Each verse's words are pinned by a hash in the file; `python3 scripts/anaf_links.py` fails if a verse's text changes.

Which links are used (`scripts/learn_pairs.py`, `word_for_word`): content words only, grammar words (STOP) left out. Old
Testament: anaf's links made by a strong method (capital letter in anaf's `method`) or by two methods or more. New Testament,
which the eflomal concordance covers: only anaf's links made by a strong method and two methods or more, and none in Japanese and
Chinese, where anaf's links to cells the concordance leaves empty were mostly wrong in the 2026-12-15 comparison. Japanese words from
anaf take back a cut kana ending (羊飼 becomes 羊飼い), a kanji cut off before them (き返らせ becomes 生き返らせ), and lose a
を or に after them; a link of kana alone is not used. Chinese words from anaf lose a 的 before them. Where
strongs.tsv has a word for a Strong's number in a verse and it is found in the verse, it is shown; anaf fills the rest
(`PREFER = 'own'`). On the New Testament Japanese verses the two agree on the same kanji and katakana in 84% of the cells
where both link a word; where they differ in a way that matters, the eflomal concordance was better 14 times and anaf 2
(a reading by K20 M4 Pro, not a person, 2026-12-15). Japanese grain: anaf cuts Japanese at changes of script, so a link
can hold part of a word (滅 for 滅びる); these are machine links and no person has checked them.

Links left out after a reading of every verse, 2026-12-23. All 552 words shown until then, in the 21 verses and five Bibles, were
read against the Greek and Hebrew word they stand for (a machine reading by K20 M4 Pro, not a person). 46 were taken out and
none was put in by hand:
- rules in `scripts/learn_pairs.py` (`form_ok`): a form that holds a negation (恐れない for "I will fear") and a form that is a
  grammar word alone ("Give" linked to "de") are not used. Where the data has a second form for the word, that one stands:
  "perish" for "shall not perish";
- `left-out.tsv`: 35 links that no rule catches, each with its reason: cut short (穏 of 穏やか, 幽 of 幽谷), the wrong word
  (導かれる, "leads", for "quiet"), or two original words in one (永生, "eternal life", for "eternal"). A test fails when a row no longer fits the data;
- a word is placed in the piece that holds most of it, and 子 is not looked for inside 弟子; "and" at the edge of an English form is left off.
- a piece of a verse that says "not" shows no words of the learner's Bible unless they say it too (`PIECE_NEGATION`): "I will fear evil"
  beside "No temeré algún mal" would turn the verse round. The whole verse in the learner's Bible stands under the pieces.

These are still machine links, and no person has checked them.
