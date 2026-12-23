# Licensed English versions in the benchmark (ESV, NIV, NLT)

Written 2026-12-05. Every page below was read on 2026-12-05 unless the line says otherwise.

## The question

Can the Biblical Benchmark (BB, in `bench/`) compare machine drafts and other versions against the ESV, NIV and NLT,
keeping their text in a private cache and never displaying it?

## The answer

| Version | Allowed for private scoring? | Why |
|---|---|---|
| NLT | **Yes**, through API.Bible | API.Bible allows a private cache refreshed within 30 days and bans only AI training. Tyndale's page has no AI clause and sends app use to API.Bible. |
| ESV | **No**, not without Crossway's written yes | Crossway bans any use of the text by an AI system. Not displaying it does not change that. |
| NIV | **No**, not without a Biblica licence | Biblica requires a licence for any use connected with AI, and its free route excludes apps with AI features. |

"As long as it is not displayed, it is fine" holds for the NLT, because API.Bible's rules are about caching,
attribution and AI training, not display. It does not hold for the ESV or the NIV: their AI clauses apply whether the
text is shown or not. This project makes machine drafts, and its scoring runs from AI coding sessions, so both
clauses apply to it.

## What each source says

### API.Bible (NLT, also NKJV and CSB)

- Terms, Acceptable Use ([api.bible/terms-and-conditions](https://api.bible/terms-and-conditions)): "All cached content
  from API.Bible must be updated at least once every 30 days".
- Same page, on AI: use "for training generative Artificial Intelligence (AI) or Large Language Models (LLMs), is
  strictly prohibited" without written consent. Scoring is not training. The BB scorers are plain arithmetic with no
  model in them.
- Same page, Starter plan: a "visible citation and hyperlink to https://api.bible within their application's
  interface". Any page that shows NLT scores carries the NLT credit line and that link.
- Same page: offline copies must be deleted or changed when API.Bible deletes or changes them.
- Docs FAQ ([docs.api.bible/common-questions](https://docs.api.bible/common-questions/)): "We recommend that you clear
  your cache every 14 days or less".
- FUMS usage reporting is required for web apps that show API.Bible content to readers
  ([licensing and access](https://docs.api.bible/quick-start/licensing-and-access/)). The scoring here is a private
  batch run, and no reader ever sees the text, so there are no views to report.
- API.Bible support, written reply of 2026-11-30 to the project's question about a full private copy for scoring: a
  full cache is fine for up to 30 days, and "there is no longer a 500 verses limit; one doc page is obsolete."
- The account is on the free Starter plan, which is non-commercial and allows 3 copyrighted Bibles. The 3 picked on
  2026-11-25 are NLT, NKJV and CSB. NIV and ESV are not among them.

### Tyndale House (NLT)

- [tyndale.com/permissions](https://www.tyndale.com/permissions), Holy Bible NLT section: up to 500 verses may be
  quoted in print or eBook form without written permission. The section has no AI clause.
- Bible App Requests section: for app use, "please visit api.Bible".
- Credit line: the one Tyndale requires is kept in `bench/text/targets/nlt.json` (`citation`) and is printed under any
  table that includes the NLT.

### Crossway (ESV)

- [crossway.org/permissions](https://www.crossway.org/permissions/): "may not be used, accessed, or processed by any
  artificial intelligence (AI) system". The examples that follow include interpreting the text.
- ESV API ([api.esv.org](https://api.esv.org/)): "You may not locally store more than 500 verses or one-half of any
  book". The API is for non-commercial use only and allows at most 5,000 queries a day.
- John 3:16-21 would fit inside the 500-verse cap. The AI clause still rules it out, and the project has no ESV API
  key. A permission request to Crossway is drafted in the maintainer's notes and held until he decides to send it.

### Biblica (NIV)

- [biblica.com/permissions](https://www.biblica.com/permissions/): "Any use of Biblica content in connection with
  artificial intelligence, machine learning" requires a licence from Biblica.
- Same page, Express Licensing through API.Bible or YouVersion: only for apps that do not "include any artificial
  intelligence or machine learning features". This project's MTS stack drafts with language models, so the Express
  route does not fit.
- A permission request to Biblica is drafted in the maintainer's notes and held, like the Crossway one.

## What was built

1. **`bench/text/engine/similarity.py`**: chrF (Popović 2015), a character n-gram F-score that is standard for
   machine translation, computed by sacrebleu with its `CHRF` defaults (character orders 1 to 6, beta 2, whitespace
   removed). Until 2026-12-23 it was our own copy of the formula, with the same numbers. The other BB scorers
   rate one text at a time with nothing to compare against.
2. **`python3 -m bench.text.compare`**: scores each text against each other text on one passage. It reads texts from
   any number of `--texts` folders, so open texts and a private folder of licensed texts can be read side by side. It
   writes `bench/text/results/compare/<passage>.json` and `.md` with ids, verse references and numbers only. A test
   checks that no verse text reaches the output.
3. **`--passage` in the maintainer's private API.Bible fetcher** (outside this repo): one API call per Bible for one
   passage, written to a private folder outside every git repo, with a `delete_by` date 30 days out. It never prints
   the text. The key is read from the macOS keychain and is never stored in a repo.
4. **`bench/text/targets/nlt.json`**: the licence, as read today, and the credit line.

Licensed text never enters git, a build or a page. `data/bench-texts/` is gitignored, the private folder is outside
the repo, and the fetcher refuses to write inside a git work tree.

## The sample run

chrF of each row scored against each column. 100 means the same wording. A low number is not a worse translation:
chrF measures surface closeness to one other wording, not quality.

**John 3:16-21** ([results](../../bench/text/results/compare/Jhn.3.16-21.md)): BSB, WEB, KJV, ASV and NET. The
lineage shows: ASV and KJV score 78.3 against each other, and WEB (a revision of the ASV) scores 74.2 against it. The
NLT row is empty until the API.Bible key is on this machine (see below). No English machine draft of this passage
exists yet. The MTS drafts of John 3:14-21 are in two Japanese dialects.

**John 1:1-18** ([results](../../bench/text/results/compare/Jhn.1.1-18.md)): the same five, plus the English MTS
pilot draft (`mts-pilot-en-general`). The draft scores 70.4 against the BSB and 71.7 against the WEB, its closest
neighbours, and 55.0 against the KJV.

## To add the NLT row

The API.Bible key is not in this Mac's keychain yet. Once it is stored under the service name `oss-bb-api-bible`:

    python3 -I ~/coding/claude-master-index/tools/oss_bb/fetch_apibible.py nlt --passage JHN.3.16-JHN.3.21
    python3 -m bench.text.compare bsb web kjv asv net nlt --passage Jhn.3.16-21 \
        --texts ~/coding/oss-bb-private/texts --texts ~/coding/oss-bb-private/texts-sample

That is one API call. Delete the sample by its `delete_by` date, or fetch it again before that date.

## Not done, and why

- The ESV and NIV are not fetched at all, not even 6 verses. Both need the publisher's written yes first.
- No numbers about named translations go on the public site. `scripts/bench_section.py` stays switched off until the
  maintainer decides.
