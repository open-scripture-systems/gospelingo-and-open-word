# Meanings of words on the cards, with their source

`meanings.tsv` gives the meaning a word card shows where the word links alone would say something wrong or unclear (a link to
one Greek word can land on a neighbouring English word). One row per word and language: the word as it stands in the verse, the
language of the meaning, the meaning, where it comes from, and a link to that revision of the page.

Five kinds of source:

- **Wiktionary** (https://en.wiktionary.org, CC BY-SA 4.0), read on 2026-12-24: a sense on the word's own page, or the
  translation table of the English word. Simplified Chinese words are looked up in their traditional form.
- **CC-CEDICT** (https://cc-cedict.org, by its contributors at MDBG, CC BY-SA 4.0), the edition of 2026-12-26: a sense of the word itself.
- **JMdict** (https://www.edrdg.org/jmdict/j_jmdict.html, by the Electronic Dictionary Research and Development Group, CC BY-SA 4.0), the
  edition of 2026-12-26: a sense or a reading of a Japanese word, looked up in its dictionary form. A Japanese meaning of a Spanish or
  Chinese word names two pages: the word's own (Wiktionary or CC-CEDICT) and the Japanese word's (JMdict).
- **word links**: the word of the other Bible that stands for the same Greek word (data/concordance).
- **the words of the verse**: the other Bible's own words in the same verse, for a phrase no dictionary lists.

The other files:

- `pieces.tsv`: what each piece of a verse says, as a whole phrase, for Spanish and Chinese from English and back, and for Japanese from and to Spanish and Chinese. ` / ` stands
  between two pieces, in the order of the cut (HAND_CUTS in scripts/learn_pairs.py). The words of a phrase are the words of the
  learner's own Bible in that verse, or a word of `meanings.tsv` or `piece-words.tsv`; a test compares them.
- `piece-words.tsv`: the words of those phrases that the learner's own Bible does not have in the verse, each with its dictionary page.
- `also-fits.tsv`: for each verse the words that are never a wrong choice in one of its gaps: the line would be true too ("The LORD is my light"), or it would
  say something false about God ("He created His one and only Son"). Every possible gap was read one by one on 2026-12-31.
- `also-order.tsv`: for a phrase of the Speaking lessons, each other order of its parts that is good language and says the same (聖書で一緒に, 一緒に聖書で). It counts
  as right. A verse of the Bible is never in this list: its order is the one its Bible has. All 214 exercises with parts to order were read on 2027-01-01.
- `choices.tsv`: for each taught word its kind (noun, verb, for Spanish also gender and number, for Japanese the form of the verb) and, where two words mean the same,
  a sense. Wrong choices are of the same kind where there are enough, and never of the same sense.
  English verbs: `verb-past` (gave), `verb-done` (given), `verb-ed` and `verb-done-ed` (created, commanded: the same word for both), `verb-s` (leads). Urdu: `verb-please` is the polite
  form for God (دیجئے), `verb-ask` the one for friends (جاؤ).
  In a verse with a gap the form is the same too; where too few words have it, the word is asked by ear instead.
  Two senses have a rule of their own in a verse with a gap: `divine` (the names of God) and `dark` (sin, death, evil, to condemn) are never a wrong choice there, because
  the verse would say something false about God. `good` (life, righteousness, to believe) is never a wrong choice where the missing word is dark: "lead us not into
  righteousness". Apart from `dark` and `good`, a shared sense means that a learner could defend either word (万民, all peoples, and 世人, the people of the world).
- `cedict-words.tsv`: the pinyin CC-CEDICT gives for the words of the 21 Chinese verses, for the test of the pinyin line.
- `ja-words.tsv`: how each taught Japanese word is read and written in our letters, with its dictionary word and that word's reading.
- `ja-readings.tsv`: each kanji of the Japanese lessons with the furigana it carries, and a dictionary word that has this reading.
- `changes-*.md`: every line changed in a review of the lessons, before and after.

Urdu (2026-12-26) has the same rules, both ways, in the same files. An Urdu verb is often a noun and a verb together (خلق کیا, "created"), so a card
shows both. In `choices.tsv` the kind of an Urdu word is the gender of a noun, a plural as it stands before a postposition (noun-op), or the form
of the verb. `Psa.23.0` is the heading of the psalm. The sources were read on that day; every line that changed is in `changes-ur-2026-12-26.md`.

A form is shown with its dictionary word in brackets. No meaning here comes from a language model. A native reader has still
to read them. This folder is adapted from Wiktionary, CC-CEDICT and JMdict and is therefore CC BY-SA 4.0 itself, apart from the code of this repository.
