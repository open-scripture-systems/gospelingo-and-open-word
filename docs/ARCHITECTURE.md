# How it fits together

The live site, https://open-scripture-systems.github.io/ , is plain files. Scripts read open Bible data, write web pages, and publish them.
There is no server behind the pages, with one exception: the optional sign-in with YouVersion keeps a reader's own progress.

```mermaid
flowchart LR
  OPEN["Open Bible data<br/>data/, and downloads in data/raw"] --> MAKE["Scripts that build<br/>scripts/, src/"]
  PAGES["Pages, their words and look<br/>frontends/, design/, lessons/"] --> MAKE
  MAKE --> STAGE["Staging<br/>make stage"] --> LIVE["Live site<br/>make ship"]
  LAB["Experiments<br/>mts/, bench/, research/"] -. "a few labelled drafts and ratings" .-> MAKE
```

## What the live site uses

Checked on 2026-12-25 on `main` at 3a2f4ac: the build was run with a record of every file it opened, the imports of the scripts were
followed, and the pages were opened on the live site. Sizes are of the files in git.

| Part | On the live site | Folder | Size | Files |
|---|---|---|---|---|
| Gospelingo, the learning app ([/learn/](https://open-scripture-systems.github.io/learn/)) | Yes | `frontends/learn`, `scripts/learn_pack.py`, `scripts/learn_pairs.py` | 1 MB | 32 |
| Open Word, the study workspace ([/workspace/](https://open-scripture-systems.github.io/workspace/)) | Yes | `frontends/workspace`, `scripts/build_workspace.py` | 2 MB | 47 |
| Word links: tap a word, see the Greek or Hebrew. Chinese, Spanish, French, Urdu | Yes, in Open Word | `data/text-links`, `scripts/text_links.py` | 12 MB | 11 |
| Word links for Japanese: a draft for the Kougo-yaku, New Testament only | Yes, in Open Word when the reader turns it on, marked as a draft | made outside git; its review sheets are in `data/kougo-align` | 1 MB | 173 |
| Words for the verses of Gospelingo, by Strong's number | Yes, in Gospelingo | `data/concordance` | 0.1 MB | 9 |
| The study tools: word study, reader, factbook and others | Yes | the other folders of `frontends/`, `src/ows` | 13 MB | 206 |
| Freedom Bible review page ([/jpnm-review/](https://open-scripture-systems.github.io/jpnm-review/)) | Yes, from 2 files of the folder | `frontends/jpnm-review` | 3 MB | 28 |
| Look and menus of every page | Yes | `design` | 0.2 MB | 13 |
| Gospel lessons ([/lessons/](https://open-scripture-systems.github.io/lessons/)) | Yes | `lessons` | 0.03 MB | 6 |
| Progress store for the YouVersion sign-in | Yes, runs at Cloudflare | `workers` | 0.01 MB | 3 |
| Translation system (MTS) | 18 of its files: the labelled Nagoya and Mikawa drafts, the reading questions, key terms. The drafts are off elsewhere (`mts_preview.SHOW`) | `mts` | 17 MB | 732 |
| Benchmark (BB) | 10 of its files: the screen guide. Bible ratings are off (`SHOW_BENCH_RESULTS`) | `bench` | 1.7 MB | 90 |
| Number and name checks, a library | No, only MTS uses it | `packages` | 0.06 MB | 10 |
| Reading notes behind the Freedom Bible review | No | `data/jpnm-review`, `data/jpnm-align` | 7.5 MB | 525 |
| Research notes | No | `research` | 0.8 MB | 58 |
| Screenshots and guides for developers | No | `docs` | 24 MB | 131 |

## From source to page

1. `scripts/fetch_data.sh` downloads the open sources into `data/raw` (not in git) and builds `data/ows.sqlite` with `src/ows/build.py`.
2. `scripts/build_workspace.py` writes the data of Open Word, with the word links from `scripts/text_links.py`.
3. `make pages` writes the data of the tools (`scripts/export_*.py`) and the whole site into `site/` (`scripts/build_site.py`).
4. `make stage` tests it and publishes a copy to staging. `make ship` publishes the same build and goes back to the old one if a check fails.

## The word links

The links are not made here from nothing. They come from
[bcv-commons part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments) (CC BY 4.0), which links about 1,800 languages to the
Greek and Hebrew. `scripts/text_links.py` keeps those of content words that pass a strict filter and finds each word again in the text we
show. [data/text-links/README.md](../data/text-links/README.md) explains the filter and how good the links are.

## The experiments

- [mts/HOW-IT-WORKS.md](../mts/HOW-IT-WORKS.md): drafting a passage in a dialect, with roles that check each other.
- [bench/HOW-IT-WORKS.md](../bench/HOW-IT-WORKS.md): rating how a Bible text reads.

Which file does what: [CODE-TOUR.md](CODE-TOUR.md). Taking one part for your own project: [REUSE.md](REUSE.md).
