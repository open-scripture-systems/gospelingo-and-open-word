# What was researched for MTS and BB, and what is still open

Each line says how it was learned:

- **code opened**: the repository was read in a session that built this part, nothing installed.
- **docs read**: papers, licence pages or help pages were read, no code.
- **used**: facts or data from it are in this repository, each with its source next to it.
- **relayed**: another session found and read it; this repository records its finding but did not re-read it.

Longer notes live in the project's private hub (`docs/research/oss-dialects/ai-translation-systems.md`,
`docs/research/oss-bb/`), which is where the survey dates and the exact commits read are kept.

## Tools for Bible translation and checking

| What | Licence | How learned | What we did with it |
|---|---|---|---|
| [Paratext](https://paratext.org) and [Scripture Forge](https://scriptureforge.org) ([web-xforge](https://github.com/sillsdev/web-xforge)) | proprietary; MIT | docs read, code opened (notes format) | drafts are written as USFM (`mts/usfm.py`) so a team can open them in Paratext; not integrated further |
| [SIL Serval](https://github.com/sillsdev/serval) and [SIL Machine](https://github.com/sillsdev/machine) | MIT | code opened | not used: they learn from a team's own translated text, which a new dialect does not have |
| [SIL AQuA](https://github.com/sil-ai/aqua-api) | MIT | code opened | idea of an issue record (draft words, source words, evidence, suggestion); its critique prompts are not public |
| [Codex editor](https://github.com/genesis-ai-dev/codex-editor) | MIT | code opened | field names of the log (`type`, `author`, `timestamp`) |
| [translationCore](https://github.com/unfoldingWord/translationCore) | GPL-2.0-or-later | code opened | field names of the human decision record, no code |
| [Greek Room](https://github.com/BibleNLP/greek-room) | BSD-3-Clause | code opened | not used: its repeated-word check treats an unspaced Japanese run as one word |
| [Wildebeest](https://github.com/uhermjakob/wildebeest) | MIT | code opened | an outside character check that can be run on a draft; not a dependency |
| [Aquilla](https://github.com/genesis-ai-dev/aquilla) | MIT | code opened (commit 07762a6) | about 30 checks by code against the Greek; we took the idea of counting negatives, and ported its number and name checks (N1, N2, P1, P5) to `packages/numbers-names` |
| [4k-bible-harness](https://github.com/peachesbpo/4k-bible-harness), [BibleSkill](https://github.com/lodebar2026/BibleSkill) | MIT | code opened | same idea of prompts in files and a key-term list by Strong's number; no code taken |
| [Fide AI FMG-Bench](https://github.com/FideAI/fmg-bench) | CC BY 4.0 | docs read | doctrine tiers on BB's creed and cross checks |
| [MQM typology](https://themqm.org/the-mqm-typology/) | CC BY 4.0 | docs read | category names for findings |
| [USFM character markers](https://ubsicap.github.io/usfm/characters/index.html) | open | docs read | `\add` for words not in the Greek |

## Evidence on multi-agent translation

From another session's survey of 2026-12-04 (relayed, hub `docs/research/oss-dialects/ai-translation-systems.md`):
the eBible Benchmark Factory found that a strong model reviewing its own draft changed nothing and that forced
revision made most drafts worse; Translating Step by Step, TransAgents and MITRA-Swarm found small gains at many times
the tokens; several judges from one model family counted as about two votes. This is why the roles here are kept
apart by what they may see, the editor need not change anything, and the output that counts is the list of questions
for people. Whether this pipeline beats one good prompt has not been measured.

## Open data the system is built from

| What | Licence | How learned |
|---|---|---|
| [STEPBible TAGNT, TAHOT, TIPNR](https://github.com/STEPBible/STEPBible-Data) | CC BY 4.0 | used |
| [Robinson-Pierpont Byzantine text](https://github.com/byztxt/byzantine-majority-text) | public domain | used (word order) |
| [SBLGNT](https://github.com/LogosBible/SBLGNT) | CC BY 4.0 | used (Greek words in the context notes, word order check) |
| unfoldingWord [notes](https://git.door43.org/unfoldingWord/en_tn), [words](https://git.door43.org/unfoldingWord/en_tw), [word links](https://git.door43.org/unfoldingWord/en_twl), [questions](https://git.door43.org/unfoldingWord/en_tq), [ULT](https://git.door43.org/unfoldingWord/en_ult), [UST](https://git.door43.org/unfoldingWord/en_ust) | CC BY-SA 4.0 | used, kept away from the roles that write text |
| [Clear Bible MACULA Greek](https://github.com/Clear-Bible/macula-greek/) | CC BY 4.0 | used |
| [OpenBible.info cross references](https://www.openbible.info/labs/cross-references/) | CC BY 4.0 | used |
| フリーダム・バイブル (Japanese Freedom Bible, [eBible.org](https://ebible.org/Scriptures/jpnm_usfm.zip)) | public domain | used as the standard text beside the drafts; no role sees it |
| [Creeds.json](https://github.com/NonlinearFruit/Creeds.json), and Schaff, *The Creeds of Christendom* (1877) | creed texts public domain; repo Unlicense | used: Creeds.json for the creed lines in `mts/checkpoints.json`; Schaff for BB's creed checks (`bench/groundtruth/creeds.json`) |

## The two dialects

| What | How learned |
|---|---|
| NINJAL [Grammar Atlas of Japanese Dialects (GAJ)](https://www2.ninjal.ac.jp/hogen/dp/gaj_all/gaj_all.html) | used: single facts restated with credit in `mts/dialects/` (research terms, no maps copied) |
| Papers in the Hiroshima University repository ([1](https://hiroshima.repo.nii.ac.jp/record/2037338/files/Ronso-Kokugokyoikugaku_17_1.pdf), [2](https://hiroshima.repo.nii.ac.jp/record/2020561/files/KokugoKyoikuKenkyu_41_1.pdf)) and Osaka University ([10.18910/23222](https://doi.org/10.18910/23222), [10.18910/23187](https://doi.org/10.18910/23187)) | used: each feature in `mts/dialects/*.json` names its source |
| Wikipedia: [名古屋弁](https://ja.wikipedia.org/wiki/名古屋弁), [三河弁](https://ja.wikipedia.org/wiki/三河弁), [大阪弁](https://ja.wikipedia.org/wiki/大阪弁) (to tell Osaka forms apart) | used, CC BY-SA, credited in `NOTICE.md` |
| Local guides: [熱田神宮](https://ja.wikipedia.org/wiki/熱田神宮), [知立神社](https://ja.wikipedia.org/wiki/知立神社), the city of Nagoya and Aichi tourism pages | used in `mts/guides/`, one note per region |
| A Mikawa-dialect scripture postcard ([Christian Today, 2022](https://www.christiantoday.co.jp/articles/31095/20220621/mikotoba-postcard-mikawaben.htm)) | docs read: earlier church work in the dialect exists |
| An open, human-checked Nagoya or Mikawa parallel text | searched, not found (relayed, same survey) |

## Test passages for the benchmark

Found by a research subagent on 2026-12-05 for the ten passages of `bench/groundtruth/passages-wide.json`
([results](bench/results-2026-12.md)); the session that wrote the set did not re-read them.

| What | Licence | How learned | What we did with it |
|---|---|---|---|
| [The eBible Corpus](https://arxiv.org/abs/2304.09919) (Akerman et al. 2023): test books per task | paper | relayed | Ruth, Numbers, Psalms and Romans chosen from its test books |
| [NLLB fine-tune card](https://huggingface.co/DavidCBaines/ebible_m2o-nllb600m-nde): Ruth, Jonah and Genesis 1 held out | model card | relayed | Ruth 1 |
| [unfoldingWord translationAcademy v24](https://cdn.door43.org/en/ta/v24/pdf/en_ta_v24.pdf): numbers, fractions, names, metaphor | CC BY-SA 4.0 | relayed | Genesis 5, Numbers 15, Acts 14, Psalm 18; references only, no text copied |
| [UBS TIPs on John 1:18](https://tips.translation.bible/story/translation-commentary-on-john-118/), [Isaiah 7:14](https://en.wikipedia.org/wiki/Isaiah_7:14), [Dixon 2020 on pistis Christou](https://thescholarship.ecu.edu/handle/10342/8697) | various | relayed | the debated verses John 1:18, Isaiah 7:14, Romans 3:22 |
| ETEN, Serval, Scripture Forge, SIL AQuA, Greek Room: a published test-verse split | | searched, not found (relayed) | none |

## Licences of other Bibles

What the ESV, NIV and NLT allow is in [docs/bench/licensed-versions.md](bench/licensed-versions.md), written by another
lane. No copyrighted translation is in a prompt, a build or git here.

## Still open

1. **Aquilla's checks.** Numbers and names are ported (packages/numbers-names); who "you" is, quotations and namesakes are
   not reused yet. It is TypeScript keyed to the SBLGNT; our base is Byzantine, so the port keys by Strong's number.
2. **One good prompt as a control:** done on John 3:14-21 Nagoya ([mts/pilot/CONTROL-TEST.md](../mts/pilot/CONTROL-TEST.md)). The pipeline kept 38 of 38 meaning units, the single prompt 35, and BB's automatic measures could not tell them apart. One passage only.
3. **A drafter from another model family**, or plain model calls instead of agents. Every role so far is a Claude model.
4. **Speakers.** No speaker of Nagoya or West Mikawa has marked a draft. Naturalness in BB is empty until one does.
5. **A reader of Greek** for the eight verses.
6. **A story passage**, to test narration: done on Mark 1:9-15 (two drafts, narrator in home speech or in standard; [mts/pilot/NARRATION-TEST.md](../mts/pilot/NARRATION-TEST.md)). Speakers have not heard them yet.
7. **East Mikawa**, which differs from West Mikawa. A sourced reference, profile and local guide exist (`mts/dialects/ja-mikawa-east.json`), and a first draft of John 3:14-21 ([mts/pilot/EAST-MIKAWA.md](../mts/pilot/EAST-MIKAWA.md)). No speaker has checked either.
8. **Licences of the dialect sources** for a draft that would be released: someone who knows licences should look
   before any draft is called CC0.

Two pieces of work are being done in other sessions and are not described here: cheap local models per role, and
scoring the ESV, NIV and NLT within their licences.
