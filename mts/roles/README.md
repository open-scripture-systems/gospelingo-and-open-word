# The roles: who drafts, who checks, and what they may not see

**Everything the roles write is a machine draft. A person's decision stands above every role.**

A good translation has several people who check each other from different sides. This folder does the same with separate runs of a
language model, one script, and at the end people. Nobody sees everything. [roles.json](roles.json) is the rule book:
`mts/pipeline.py` builds each prompt from it and from nothing else.

| # | Role | Sees | Does not see | Writes | Stops when |
|---|---|---|---|---|---|
| 1 | Source reader | Greek words with senses and grammar, counts over the passage | any draft | meaning units, ambiguities, what is easily lost | every content word has a unit; it does not choose between readings |
| 2 | Drafter | preface, reader profile, key terms, unit list, Greek, context, dialect reference, human decisions | any existing Japanese Bible | one draft with added words, choices, term map, links, dialect forms with sources | one draft |
| 3 | Consistency and key terms (a script) | draft, Greek, key terms, dialect markers, human decisions | | term, repetition, link, marker and human-decision findings | same draft, same findings |
| 4 | Back-translator | the numbered Japanese lines only | Greek, passage name, profile, preface | English of each line, words it could not be sure of | it does not repair from memory |
| 5 | Accuracy checker | Greek, unit list, draft, back-translation, preface | any existing Japanese Bible | a status for every unit, added meaning, findings | every unit has a status |
| 6 | Doctrine reader | creed and cross checkpoints, Greek, draft | back-translation | kept, concern or cannot tell per checkpoint; what no checkpoint covers | it points at verses and judges nobody |
| 7 | Dialect checker | profile, dialect reference, draft | Greek | each form with its source or "no source found", mixing, caricature risk, questions for a speaker | no naturalness score, ever |
| 8 | Adversarial reader | profile, draft | Greek, notes, checkpoints | what it understood, then how the text can be misheard, laughed at or misused | at most 12 findings |
| 9 | Editor | draft, findings, Greek words, preface, profile, key terms, dialect reference, human decisions | any existing Japanese Bible, the share-alike notes | one decision per finding, small corrections, every disagreement with both sides | one round; it never averages |
| 10 | Recheck | Greek, unit list, edits | the discussion | better, same or worse per edit | a worse edit goes to a person |
| 14 | Recheck of a person's decision | Greek, unit list, the change a person chose, the text | the discussion | better, same or worse | worse goes back to the person and does not undo the decision |
| 11 | People | everything | | accept, change or reject per verse (`mts/review.py`) | binds every later draft |

## Two products

Which of the two a language needs is open for each language. Both come out as data with a label, and both can stand side by side.

- **A draft translation** (roles 1 to 11): the passage in the reader's language. `HANDOVER.json` carries label, status, origin, model and date on every verse.
  It withholds itself, without the text, while a person has said no, people differ, a form of another place or a famous ending stands in it, a piece of meaning is
  missing, or the accuracy or doctrine reader has a serious point open. Whether the whole sounds like a caricature is asked of speakers.
- **A commentary beside an open Bible that exists** (roles 12 and 13): the Bible text stays as it is, and short notes stand next to it. The commentator
  sees the open text, the sourced notes and the local guide; every note names its source. The commentary checker gives each note one status,
  and a note that is not "supported" is left out of `COMMENTARY.json` and listed with the reason. Local information comes only from `mts/guides/`,
  stands in notes of its own, and is marked. `pipeline.py new RUN PASSAGE PROFILE --product commentary --open-text jpnm` starts one. Notes are in plain standard
  language, and they are CC BY-SA 4.0 because they restate unfoldingWord material.

## A run

```
python3 -I mts/pipeline.py new mts/pilot/runs/NAME Jhn.3.16-21 ja-nagoya --open-text jpnm
python3 -I mts/pipeline.py prepare mts/pilot/runs/NAME source-reader     # writes the prompt file
python3 -I mts/pipeline.py record  mts/pilot/runs/NAME source-reader answer.json --model MODEL
...                                                                     # the same for each role, in order
python3 -I mts/pipeline.py check   mts/pilot/runs/NAME                   # the script, after the drafter and after the editor
python3 -I mts/pipeline.py verify  mts/pilot/runs/NAME
```

- **Written hand-offs.** Every prompt and every answer is a file in the run folder. A role gets nothing by word of mouth.
- **Refused answers.** An answer with the wrong shape, a unit without a status, a finding without a decision or a checkpoint without an
  answer is refused. Its text goes to `refused/`, the reasons go into the log, and the role is asked again. In the two runs of John 3:14-21 the session corrected a list by hand
  in place of asking again; that stands under `deviation` in `run.json` and at the top of `REPORT.md`.
- **The log** (`log.jsonl`, append only) has the role, its version, the model, the time and the sha256 of prompt and answer.
- **What can be repeated.** Prompts are rebuilt byte for byte as long as the inputs are the same, and `pipeline.py verify` says which have changed since. The script gives the
  same findings for the same version of itself; it has been improved since the first run, so a new check can show more. A model will not give the same
  words twice, so a second run is a second opinion and not a check that the first was right.
- **A new attempt is a new run folder, and an answer is not overwritten.** That makes hidden redraws harder, not impossible: a folder can be deleted. It has happened
  once, and was put right: the first start of the Nagoya run was stopped for a licence reason and its folder removed. It is back, with the reason in its `run.json` and the
  draft that nobody had read (`runs/Jhn.3.16-21.ja-nagoya.stopped`). A stopped run stays.
- **What each role may see is built in, what else it opens is only asked.** A script builds each prompt from the list in `roles.json`, and a test checks that the prompt of a
  blind role has no Greek and no passage name. But in the first runs each role was an agent with file tools, asked to open nothing else. We read the transcripts afterwards:
  we found no agent opening more than its own prompt, its answer and a helper script of its own (`audit.json` in each run says how we looked). Plain model calls without tools would close this gap.
- **A model has read Bibles in training**, so a blind role can still recognize the text. The back-translator is asked to say so, and it did.
- **The gate protects the site, not the repository.** While it is withheld, `HANDOVER.json` holds no verse, no question and no reason in words, because those quote the draft; it gives only their ids and verses. `REPORT.md`, `SHEET.html` and `DRAFT.usfm` in the same folder
  hold the draft, so they become public if the repository does. To open the gate a person writes why, who and when (`run_report.py --judged`); the script cannot know who
  typed it, and the entry goes into the hand-over for all to see.

## What people decide, and what it does

Each answer on a review sheet says **what** the person judged: how it sounds, what it means, doctrine, or use in a church. A cousin who says "yes, we talk like that" has not
said that the meaning is right. So wording becomes fixed for later drafts only when somebody said yes to the sound and somebody said yes to the meaning, for the same words,
and nobody stands against them. Whoever changes a wording says no to the old one. When people differ, nothing is fixed, and the difference shows as a finding. Where a name is not safe a person uses a code of their own.

A person can also settle one point of a finished run by choosing a wording: `pipeline.py decide RUN DECISION.json` (`person.json` in the run). It changes only what it says it changes, it is
logged as `user-edit`, and the point counts as settled only after a new reader with the Greek has looked at the change. It is no yes to the rest of the draft.

## What the script role really catches

`mts/planted_errors.py` breaks the finished Nagoya draft in 23 ways, ten of them from two reviews; an engineer found that the first script caught 4 of 11. The script now
finds 17: a varied, dropped or softened key term, a lost repetition, a dropped link, a lost, added or turned negation, a famous ending, a form of Osaka, an added number
("the twelve who" for "whoever") and an added name (イエス for "his Son"). It misses six, and they are
serious: light and darkness changed round, a whole added sentence, "some of those who" for "whoever", a dropped "already", an added local word, and who believes in whom turned
round. **So the rule that every added word is marked has no code behind it yet.** We chose the breaks by hand, some after we knew the script, so 17 of 23 is not a rate.

The number and name checks (`packages/numbers-names`, 2026-12-05) are Aquilla's, ported: every number and every name of the Greek verse should stand in the draft verse, and
the draft should write no number and no name that the Greek does not have. John 3:16-21 has no number and no name in the Greek, so the two planted breaks only try the "added"
half; the "missing" half is tried in `packages/numbers-names/tests` on Mark 1:9 and 1:13 and on small made-up drafts. On the finished runs of John 3:14-21 (Nagoya and
West Mikawa) the checks raise nothing: the Greek there has one name, Moses in 3:14, and both drafts have モーセ. Weak points: a number is read from kanji and digits, so a
number written another way (an hour turned into a time of day, 十二時 for the sixth hour) is reported twice and a person decides; "one" is never reported as added, since
一 and ひとり stand in words that are no count (ひとり子, 唯一); the list of words whose numeral is no number (十字架, 万物) is short and no speaker has checked it; TAGNT
gives a word joined from two numbers (δεκαοκτώ, eighteen) one Strong's number, so it is read as ten; Strong's numbers without TAGNT's letters put Jesus and Joshua
together; a name form comes only from `packages/numbers-names/src/numbers_names/ja-names.json` (33 names, each counted in the Freedom Bible), so a draft that writes ペトロ for ペテロ is told that Peter
is missing, and a name the list lacks is reported as not checked.

To see how often the checks speak on a published translation, they were run once over the whole New Testament of the Freedom Bible (jpnm) against TAGNT's Byzantine
words (2026-12-05, a script in a scratch folder, not kept). Numbers: 1,027 of the Greek's 1,072 found; 45 reported missing (mostly an hour turned into a time of day), and
180 numbers reported as added in 7,944 verses, most of them 二人 where the Greek says them of two people. Names: of 4,054 Greek names, 2,469 have a listed form and 3 of
those were reported missing; 1,585 are not on the list; and 729 names were reported as added, 330 of them イエス where the Greek says he. A published translation may
make such things plain; in an MTS draft the rule is that an added word stands in brackets, and a bracketed name or number is not reported.

"42 of 42 key terms" means that the drafter's own list of words is true of its text and follows the key-term list. It does not show that the list itself is right.

**The model roles on a broken draft** (`runs/Jhn.3.16-21.ja-nagoya.planted/RESULT.md`): with four gross errors planted, the accuracy checker and the doctrine reader, who
have the Greek, found all four and raised nothing serious on the two clean verses. The blind back-translator put two of the four right from memory, so a text that translates
back well proves nothing. One try, errors chosen by us, a verse every model knows.

## For the family and other speakers

`mts/family_pages.py` makes two pages for a phone: one to read the draft aloud and mark each line, and one with 30 everyday sentences and 24 words to say the home way
(`mts/dialects/family-sentences.ja.json`). They send nothing. Recordings are made with the phone's own recorder and stay with the family. People give a code and no name. Each line
of the sheet carries a short hash of the wording, so an answer never counts for a draft the speaker did not hear. Whether a narrator should speak the dialect too cannot be asked with
this passage, which has no narrator beside people who talk; it needs a story.

## Weak points we know

- All model roles are Claude models. They share training and can be wrong together. Using two of them (a different one for the blind
  roles) lowers this a little and does not remove it.
- The preface, key-term list, checkpoints and dialect reference are drafts that no person has approved.
- **In three runs the editor changed two verses** (くれた to 与えた, and one sentence joined), and a new reader called both better. Everything else the checkers wrote became a
  question for people: 12 in each run. About 150,000 tokens a verse in the first run and 110,000 to 140,000 in the next two, most of it the fixed cost of starting an agent.
- The two drafters of John 3:14-21 chose much the same words, because they are the same model with the same brief. Two drafts by one model are not two witnesses.
- The roles read one passage at a time. Consistency over a whole book rests on the key-term list.
- **Outside evidence says that more roles add little by themselves.** In the tests we could find, a strong model that reviewed its own draft changed
  nothing, being forced to revise made most drafts worse, and several judges of one family count as about two votes
  (survey of 2026-12-04, kept in the project's research notes: eBible Benchmark Factory, Google's "Translating Step by Step", MITRA-Swarm and
  others). So the roles here are kept apart by what they may see and not by name, the editor has no duty to change anything, and what counts is the
  list of questions they leave for people. Whether this pipeline gives a better draft than one good prompt has **not** been measured.
- **One good prompt was tried against the roles** (2026-12-05, [CONTROL-TEST.md](../pilot/CONTROL-TEST.md)). On John 3:14-21 the single prompt lost 3 of 38
  meaning units that the edit round of the pipeline had fixed. One passage; the checkers are Claude models too. The control is a variant
  in `roles.json` (`variants`), run with `pipeline.py new ... --variant drafter=single-prompt` and `mts/control.py`.
- **Editor version 2 (2026-12-05).** Two editors were refused for the same cause: a fix the script asked for that changes only the record of
  a verse (term_map, links, dialect_forms, notes) had no place in version 1. Now it goes in `revised_verses` alone, with the text unchanged;
  `edits` holds only changes of the text. The message that hands a prompt to a model says only to read the prompt file and answer: rules
  belong in the versioned prompt, so the prompt file stays the whole record.
- **The checkers move on their own** ([CHECKER-NOISE.md](../pilot/CHECKER-NOISE.md)). The accuracy checker, given the same prompt six times,
  moved by up to 2 of 38 units. The back-translation moves more. A difference of 2 units or fewer is no measured difference, and a majority
  of three answers halves the spread. A fixed temperature made the Qwen back-translator steady and steadily wrong.
- A finding count is not a quality measure. A careful draft with a strict checker has more findings than a poor one with a lazy checker.

## What was reused (read 2026-12-04, code opened, nothing installed)

| Project | Licence | What we took |
|---|---|---|
| [MQM typology](https://themqm.org/the-mqm-typology/), The MQM Council | CC BY 4.0 | names of accuracy categories and the severities critical, major, minor (`categories` in roles.json) |
| [SIL AQuA](https://github.com/sil-ai/aqua-api) | MIT | the idea of an issue record with draft words, source words, evidence and suggestion. Its `agent-critique` runner is not public, so its prompts could not be read |
| [Codex editor](https://github.com/genesis-ai-dev/codex-editor) | MIT | log field names `type` (`llm-generation`), `author`, `timestamp` |
| [translationCore](https://github.com/unfoldingWord/translationCore) | GPL-2.0-or-later | field names of the human decision record (already in `mts/review.py`), no code |
| [Wildebeest](https://github.com/uhermjakob/wildebeest) | MIT | an outside character check that can be run on a draft (`wb-ana`); it is not a dependency |
| [Greek Room](https://github.com/BibleNLP/greek-room) | BSD-3-Clause | not used: its repeated-word check counts an unspaced Japanese run as one word |
| [Serval and Machine](https://github.com/sillsdev/serval) | MIT | not used: they need a team's own translated text to learn from, and their quality labels need engine scores |
| [Aquilla](https://github.com/genesis-ai-dev/aquilla) (Frontier R&D) | MIT; its data pack is CC BY and CC BY-SA | almost 30 checks by code against the Greek. Our script counts negatives (the idea is theirs, M3). The number and name checks are its N1, N2, P1 and P5, ported to Python in `packages/numbers-names` from commit 07762a6 (read 2026-12-05): `db/shared/bible-checks/greek-numbers.ts` (which words make one number, multipliers, "about", a lone "one" that is no count, and its table of numeral values, which we key by Strong's number), `number-match.ts`, `evaluate-pack-a.ts`, `evaluate-names.ts`, `name-match.ts`, `text-match.ts`; also read `src/lib/lqa/bible-builtin-checks.ts`, `docs/JEV-SHADOW-EVAL-2026-10-06.md` and `scripts/lib/bible-mutations.ts` (its planted name swaps and drops). Nothing from its data pack is copied. Built new because Aquilla does not have them: Japanese numerals, the check for an added number, and the Japanese name list. Still theirs to reuse: who "you" is, quotations, namesakes. It is TypeScript keyed to the SBLGNT, and our base is Byzantine |
| [4k-bible-harness](https://github.com/peachesbpo/4k-bible-harness) | MIT | closest relative (analyst, reviewer, corrector with prompt files). Same idea of prompts in files and a manifest; no code taken, it makes expanded English study text and has no blind back-translation |
| [BibleSkill](https://github.com/lodebar2026/BibleSkill) | MIT | same idea of a glossary grouped by Strong's number; no code taken |

New here, because nothing found had it: who may see what, written as data from which a script builds each prompt, the dialect roles with a source per
form, the creed and cross checkpoints, the editor's duty to keep disagreements, and a person's decision that binds later drafts.
