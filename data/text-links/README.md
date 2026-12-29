# Word links of the English, Japanese, Chinese, Spanish, French and Urdu Bibles

`bsb.tsv`, the English Berean Standard Bible, is of another kind: its 377,121 links come from the publisher's own translation
tables (bsb_tables.xlsx, public domain since 2023-04-30), not from a program. `scripts/bsb_links.py` says how they are read and
what is left out. An English page starts with them on. All the rest of this page is about the other files.

A reader of the Study Workspace taps a word of one of these Bibles and sees the Greek or Hebrew word behind it. **These are
machine links (all but `bsb.tsv`). No person has checked them.** The readings below were made by an AI model, not by a person who reads Greek, Hebrew,
Chinese and Spanish. French and Urdu have a section of their own below; a drawn sample of them was read on 2026-12-24.

| File | `ccb.tsv` | `pdt.tsv` | `cmn.tsv` | `spa.tsv` |
|---|---|---|---|---|
| Text | Open Chinese Contemporary Bible (当代译本), simplified, Biblica (eBible.org cmncbs), CC BY-SA 4.0 | Palabra de Dios para ti (eBible.org spapddpt), CC BY 4.0 | 新标点和合本, Chinese Union Version, simplified (eBible.org cmn-cu89s), marked public domain by eBible.org | Reina-Valera 1909 (eBible.org spaRV1909), public domain |
| In the workspace | opens first in Chinese | opens first in Spanish | second choice | second choice |
| Same edition in the dataset | `cmn_cbs` | `spa_pdt` | `cmn_cu1` | `spa_r09` |
| Chapters with the same text | 1,177 of 1,189 | 1,177 of 1,189 | 1,166 of 1,189 | 1,185 of 1,189 |
| Chapters with the same text but for some words, linked since 2026-12-26 | 12 | 12 | 21 | 4 |
| Links | 117,087 in 29,554 verses | 175,008 in 30,735 verses | 153,041 in 30,446 verses | 195,023 in 30,744 verses |
| Kept, of the dataset's links of content words | 43% | 62% | 54% | 68% |

The links are [bcv-commons part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments) (CC BY 4.0, made by
[anaf](https://github.com/bcv-commons/anaf); source analysis MACULA Greek and Hebrew, Clear Bible, CC BY 4.0) at revision
`ecf8b10a`. The link files hold numbers only, no Bible text, and are shared under CC BY 4.0 too. No code of anaf is used (its code is MIT since 2026-12-16, GPL-3.0 before).

## How they are read

`scripts/text_links.py` makes the files and explains the format. In short:

1. **Same text, or the same but for some words.** Each chapter's text fingerprint must be the dataset's. Where it is not, the text that was linked
   is read from the [Free Use Bible API](https://bible.helloao.org/) (the same editions under the dataset's own ids; `linked_text()`), the
   fingerprint proves that it is that text, and a link stays when every word of it stands in both texts (`carried()`). What differs is a speaker's
   name or a heading inside a verse, a joined word, or the last verses of 2 Corinthians. For 15 chapters of the Union Version the API no
   longer has the section heading that stood inside a verse; it was found by trying, and counts only because the chapter then has the
   dataset's fingerprint (`HEADINGS`). Ten of the twelve books concerned were checked with the eight digits of the whole book too.
   **Without links: 2 Samuel 19 and John 18 of the Union Version**, whose heading was not found.
2. **The word is found again, not its number.** The dataset counts the words of Nestle 1904; the workspace shows the SBLGNT.
   Greek words are matched by their letters, Hebrew words by their Strong's number, in order. (Taking the ids over as they
   are puts 5,221 Greek words on a wrong neighbour.)
3. **Filter.** Content words only; links of the dataset's strong method only; a pair of words linked at least twice; two methods that
   agree, or a usual rendering of that word; no word of the translation claimed twice; no link that holds only small words.
4. **Whole words in Chinese.** The dataset links single characters. A link grows to the whole word (jieba), without 的 or 了 at its edge.
   A phrase that the word list holds as one entry (神爱世人 in John 3:16, 天地) is divided where the strong links divide it.
5. **The "not" of another word leaves a Chinese link (2026-12-24).** Step 4 had joined the 不 of 不能 to δύναται (is able) in John 10:35, though
   the dataset itself links that 不 to οὐ (not). Now a 不, 没, 未, 勿, 无 or 莫 leaves the link: 能 opens δύναται, and the 不 is no link. (On a phone
   the browser itself moves a tap beside a link onto it, so a tap on 不 can open the card of 能; the card says 能.)
   The rest must still be a word for the original: the same Bible uses it on its own for that word at least twice, or it is in a short
   list that was read pair by pair (`STILL`). If not, there is no link (住地 of 不住地, 找 of 找不着). A word that says no itself keeps its
   character: in verses with no "not" at all, most links of ἀδικία hold one too (不义). What the rule cannot settle is left out. Code:
   `positive()`. Union Version: 564 links shortened, 316 left out. Contemporary Bible: 391 shortened, 277 left out. No other link changed,
   none was added, and the two Spanish files are the same byte for byte. Among those left out are right ones (坦然无惧, 不多).
6. **Pinned.** Each verse carries a hash of its text and of its Greek or Hebrew words. If either changes, that verse loses its links.

**Reading of the chapters brought back (2026-12-26, seed 20261226).** 120 links a text, drawn only from the chapters that had none before, each read
in its verse by an AI model with the English gloss of the Greek or Hebrew. Set `brought back` in `sample.tsv`.

| | chapters | links in them | read | right | partly | wrong |
|---|---|---|---|---|---|---|
| Contemporary Bible | 12 | 1,076 | 120 | 115 | 5 | 0 |
| Union Version | 21 | 2,856 | 120 | 112 | 8 | 0 |
| Palabra de Dios para ti | 12 | 1,499 | 120 | 117 | 2 | 1 |
| Reina-Valera 1909 | 4 | 742 | 120 | 120 | 0 | 0 |

Partly: a neighbour's character (神在 for "God") or half of a double name. Wrong: Sng 4:3, *mejillas* on the word for "slice". The Chinese pair counts grew with the new
chapters, so in the other chapters 277 links of the Union Version and 171 of the Contemporary Bible were added, and 150 and 53 left out, by the same rules.
The two Spanish files changed in no other chapter.

## How they were measured (2026-12-23)

**Reading of a drawn sample.** Seed 20261223, 150 links a language before the filter, a third each from the Gospels, the letters and the Old
Testament, cut in two halves. The filter was set on the first half and then not changed. Held out: the second half's links that the
filter keeps, filled up to 75 with fresh kept links. Then 75 more a language drawn from the files, all books. After that the
compound rule (step 4) was added for Chinese, because John 3:16 had lost its first words. It took three forms; after each one the links it
changed were drawn afresh and read, and at the end the finished file again. Right = the
original word's own rendering; partly = right, with a neighbour's word in it or a part missing; wrong = another word. Every
reading is in `sample.tsv`.

The two modern texts came last (seed `20261223-modern-<text>`). The filter was not touched for them, so all 150 of their readings, a third
each from the Gospels, the letters and the Old Testament, are held out.

| | read | right | partly | wrong |
|---|---|---|---|---|
| **Open Chinese Contemporary Bible, finished file** | 150 | 141 | 6 | 3 (2.0%) |
| **Palabra de Dios para ti, finished file** | 150 | 149 | 1 | 0 |
| Chinese (Union Version), before the filter (both halves) | 150 | 113 | 18 | 19 |
| Chinese, held out, kept links | 75 | 68 | 5 | 2 (2.7%) |
| Chinese, file before the compound rule | 75 | 71 | 4 | 0 |
| Chinese, compound rule, first form: links it changed | 75 | 71 | 4 | 0 |
| Chinese, compound rule, second form: links it changed | 75 | 56 | 19 | 0 |
| Chinese, compound rule, final form: links it changed | 75 | 66 | 8 | 1 (1.3%) |
| **Chinese, finished file** | 75 | 70 | 5 | 0 |
| Spanish (Reina-Valera 1909), before the filter (both halves) | 150 | 141 | 5 | 4 |
| Spanish, held out, kept links | 75 | 75 | 0 | 0 |
| **Spanish, finished file** | 75 | 75 | 0 | 0 |

All these readings were made before step 5 of the list above. A first form of step 5 was read on 60 shortened links by a machine reader that had not made them:
53 right, 5 partly, 2 wrong. Its findings led to the form above. The form above was then read by the same machine
reader, all 955 shortened links in their clause: 946 right, 9 partly, none wrong, and none says the opposite. The 9 stood in the same place
before. Of 60 drawn from the 593 left out, 12 had been right. No person who knows these languages has read them yet.

Two limits. The reader knew that the links of the fill-up and of the later sets were kept ones. And reading the held-out half is what showed
that ids could not be taken over (step 2): that mistake was then corrected; the filter was not touched.

**Against links made by people**, as a second witness for the two older texts (none was found for the modern ones) (used to measure only, nothing of either is in these files). The share of kept
links that have no word in common with the hand-made link:

- Spanish New Testament: 5.1% of 38,992 (10.2% before the filter), against Clear-Bible/Alignments `SBLGNT-RV09-manual` (BiblioNexus, CC BY 4.0);
- Chinese: 3.9% of 30,761 in the New Testament and 3.8% of 112,120 in the Old (13.0% and 12.5% before), against the Strong's tags of the
  CrossWire ChiUns module (from bible.fhl.net, which states the GNU FDL for them).

Some of these differences are slips on the hand-made side, so they are a ceiling and not the error rate. The filter was explored
with these numbers in view, so they are not a held-out result; the reading above is.

## French and Urdu (since 2026-12-24)

| File | `fra.tsv` | `urd.tsv` |
|---|---|---|
| Text | Louis Segond 1910 (eBible.org fraLSG), public domain | Open Urdu Contemporary Version, Biblica (eBible.org urdoucv), CC BY-SA 4.0 |
| Same edition in the dataset | `fra_lsg` | `urd_oucv` |
| Chapters with the same text | 1,149 of 1,189 | 1,164 of 1,189 |
| Chapters with the same text but for some words, linked since 2026-12-26 | 40 | 25 |
| Links | 201,541 in 30,874 verses | 147,401 in 30,525 verses |
| Kept, of the dataset's links of content words | 70% | 52% |

Steps 1, 2, 3 and 5 above hold here too. What is different:

- **A chapter that differs in a few words keeps its links.** In 40 French and 25 Urdu chapters the text on the page is not the one that was linked: a
  joined word is set right (Acts 9:11, Saulde and Saul de), a heading or a speaker's name that stood inside a verse is not shown, or a
  first letter changed (John 3:19). The text that was linked is read from the [Free Use Bible API](https://bible.helloao.org/), which has both
  editions under the dataset's own ids, and the dataset's fingerprint proves it for all 65 chapters. A link stays when every word of it
  stands in both texts, at its place in the verse on the page. The words that differ have no link. No Bible text is changed.
- **2 Corinthians 13.** The page has the last verses in another division than the dataset; a word that stands in another verse has no link.
- **Verse numbers.** Louis Segond counts the title of a Psalm as a verse. The dataset's verse tables (made from STEPBible's TVTMS) say which Hebrew
  verse belongs to which French one; the file then holds both numbers (`Psa.51.3>1`), and the page opens Hebrew verse 1 while the
  reader stays on 51:3. 1,317 verses have another number. A verse with no certain partner has no links: a Psalm's title, a verse that holds two
  Hebrew verses, a verse whose partner is in another chapter.
- **Small words** come from published lists (`small-fra.txt`, CC0; `small-urd.txt`, MIT). The dataset has no pair counts for these two texts, so they are
  counted here, as for Chinese.
- **Vowel marks.** The dataset writes Urdu without them. A link takes the marks of its letters with it.

**What the Chinese links taught** (`tidy()` and `misleads()`; every case is a test, written before the code):

| Fault | Example | Now |
|---|---|---|
| The original says no itself, the translation with a separate "not": the other half alone is the opposite | ἀπιστέω, ne le *crurent* point (Mrk 16:11) | no link |
| "sans" or "non" belongs to the word | נֶצַח, sans *cesse*, for ever (Psa 103:9) | no link |
| The "not" of the original is inside the word | אבה "be willing", انکار "refusal" (Lev 26:21) | no link |
| Half of a word | *Puissant* of Tout-Puissant; فائدہ (use) of بے فائدہ (in vain) | the whole word, or no link when another word of the original holds the other half |

To set these rules, every pair of link and original word was listed that stands beside a "not", has a negative word in it, or never stands without the
same neighbour. They were read as pairs, by an AI model, not each in its verse.

**Reading (2026-12-24, seed 20261224).** Of the finished files, 150 links a language drawn from all books, and 100 more that stand near a "not". One AI
reader a language read each link in its verse, with the English glosses of the Greek or Hebrew. The rules were not changed after it.

| | read | right | partly | wrong | opposite |
|---|---|---|---|---|---|
| French, drawn | 150 | 144 | 6 | 0 | 0 |
| French, near a "not" | 100 | 97 | 2 | 1 | 0 |
| Urdu, drawn | 150 | 143 | 2 | 5 | 0 |
| Urdu, near a "not" | 100 | 95 | 1 | 4 | 0 |

The Urdu faults are mostly a word that stands twice in the verse, or one of two words with nearly the same sense (قوت and طاقت in Est 10:2). Every reading is in
`sample.tsv` (sets `drawn` and `near-not`).

**Reading of the chapters brought back (2026-12-26, seed 20261226).** 120 links a language, drawn only from the 33 French and 25 Urdu chapters that had
none before (7,456 and 3,519 links), read in their verse by an AI model in the same way: French 116 right, 4 partly, 0 wrong; Urdu 118 right, 1 partly, 1 wrong
(John 19:29, the sponge for "having put"). Set `brought back` in `sample.tsv`. The new chapters also raise the pair counts, so in the other
chapters 448 French and 289 Urdu links were added and 22 and 202 left out by the same rules.

## Japanese: the Freedom Bible (since 2026-12-26)

`jpnm.tsv` holds 208,185 links in 30,799 verses of the Freedom Bible (フリーダム・バイブル, eBible.org jpnm, public domain): 163,202 in all 929 chapters
of the Old Testament and 44,983 in 256 chapters of the New. No person has checked them. The numbers below come from an AI model.

**Where they come from.** Two programs linked the words: the dataset above (edition `jpnm`) and [eflomal](https://github.com/robertostling/eflomal), run on whole
Japanese words. Rules then took away the links that only one of them made, and the weak ones. That work, now 208,457 links in 63 books (third version, 2026-12-28), was done outside
this repository. `scripts/jpnm_links.py` brings it into this file format. It needs the folder of that work (`--from`), so it cannot be run from this repository alone.

**What the step to the page left out**

| Links | Why |
|---|---|
| 232 | the word of the linked text is not found in the SBLGNT or TAHOT verse |
| 40 | another word, with another number, stands there |

2 Corinthians 13:12 to 14 are numbered in another way in the linked file; they are found by their text.

**Chapters without links**: Mark 1 (its text changed after the dataset was made, so only one program saw it), Philemon, 2 John and 3 John (not part of the
63 books). There the page takes the links of the Kougo-yaku.

**Which Japanese Bible comes first** has not changed. The page opens on the Freedom Bible (since 2026-11-25). Switching the links on, or `links=1` in the address, brings
the Kougo-yaku to the front in the New Testament, as before; the Freedom Bible shows its links on its own tab, or with `bible=jpnm`. In the Old Testament, where the Kougo-yaku
has no links, the Freedom Bible stays in front and now shows its own.

**Third version (2026-12-28).** An AI model read every link beside its Greek or Hebrew verse, each at least twice, and every link that one
reading called wrong or doubtful is gone, with the same kind of mistake in all books. No link was added. After that three random draws of 1,500 links,
two readings each, still had 6 mistakes in 4,500: 5 links a little too short or too long, and 1 on the other of two Hebrew words with the same number. These
are out as well. No draw was free of mistakes, so about 1 link in 750 may still have one. All readings are by the same AI model.

**Reading of the second version (2026-12-26).** Links that no one had read before, drawn from all books, each read in its verse. "Partly": the stretch cuts a word or takes in its neighbour.

| | read | right | partly | wrong |
|---|---|---|---|---|
| First draw, Old Testament | 100 | 95 | 5 | 0 |
| First draw, New Testament | 30 | 27 | 1 | 2 |
| Second draw, Old Testament | 100 | 99 | 1 | 0 |
| Second draw, New Testament | 30 | 29 | 1 | 0 |
| Links the repair changed | 40 | 39 | 0 | 1 |

The first draw was read by two readers of two AI models; the table has the stricter one. It showed three kinds of fault, and `neat()` in `scripts/jpnm_links.py` repairs each
of them everywhere, 652 links: 全 of 全イスラエル belongs to the word "all" beside it; a word was cut before its last letter (らく|だ, なけれ|ば);
この is not the τοῦτο of διὰ τοῦτο. The same repair now stands in the source work too, so the script finds nothing left to do. The second draw was made after the repair and read by a third reader. No rule was changed after it; 12 links that this or an earlier reading judged wrong were then taken out one by one. Both draws are in `sample.tsv`.

**Weak**: a little more than half of the main words have no link. A verb carries its Japanese negation with it (通らなかった on "pass"), because the two cannot be cut
apart. Where a word stands twice in a verse, a link can sit on the other one.

## The Chinese compound rule, for reuse

Code: `whole_words()` in `scripts/text_links.py` (MIT, like the rest of this repository's code). Input: a verse, the character positions
of every link, and which links were made by the strong method (`E`).

1. Cut the verse into words with jieba 0.42.1 (its own word list).
2. A word held by one strong link, or by none: a link on any of its characters takes the whole word (世 becomes 世人).
3. A word that two or more strong links hold, on different characters and from its first character on, is divided: each link keeps its own
   characters (神 | 爱 | 世人). A character no link holds goes with the one before it, unless it is a small word (`small` in `TEXTS`:
   之, 里, 所, 必 and so on), which goes with none.
4. If two links hold the same character, the word is not divided, and `keep()` then drops the links that claim it together.
5. 的 at either edge and 了 at the end are taken off.

Readings: `sample.tsv`, columns text, set, verse, original, translation, kept, reading. The two samples to start from are the sets
`held out` with `held out, drawn from the kept links` (before the rule), and `finished file` (after it). The sets named `compound
rule, ...` hold only links the rule changed; the second form shows what step 3 does without the exception for small words.

## What is weak

- More than half of the links of the Contemporary Bible, and between 30% and 50% of the others, are left out, so many words open nothing.
- Chinese has 不, 没 and 无 with no link of their own where the original's "not" is only a small word, so they are no links. With a mouse a click on
  them opens nothing; on a phone the tap can open the word beside them.
- Some Chinese words are marked with a neighbour (丰年 for "years", 有大 for "great"), and a few names are cut (拦 of 以拦 in Jer 49:38).
- Where a word stands twice in a verse, a link can sit on the other one (接待 in Mrk 9:37).
- Articles, prepositions, pronouns and particles have no links at all.
- French: where the French verse number differs, the page still sets French verse 12 beside Hebrew verse 12, and the cross references of verse 12 are those of
  the English number. This is older than the links; only a tap on a linked word goes to the right verse.
- Next step: a reader of each language goes through a sample on the review page, as for the Japanese links.

`sample.tsv` quotes single words of the seven texts; those of the Open Chinese and the Open Urdu Contemporary Bible are under CC BY-SA 4.0 (© Biblica, Inc.).
