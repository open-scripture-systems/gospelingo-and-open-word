# Code tour

Where each part of the system lives and what to open first. Everything is Python 3 with the standard library only (the one exception is
`mts/render.py`, whose API call needs the `anthropic` package and is not used by the pipeline), and every script is run
from the repository root. The picture of the whole is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Start here

| If you want to | Open |
|---|---|
| see how a passage becomes a draft | `mts/pipeline.py`, then `mts/roles/roles.json` and `mts/roles/README.md` |
| see one finished run | `mts/pilot/runs/Jhn.3.14-21.ja-nagoya/REPORT.md` ([sample](SAMPLE-MACHINE-TRANSLATION.md)) |
| see how a text is rated | `bench/text/run.py`, then `bench/RUBRIC.md` |
| see the rules a translation follows | `mts/TRANSLATORS-PREFACE.md` and `mts/METHOD.md` |
| take one part for your own project | [REUSE.md](REUSE.md) |
| run the tests | `make check` (unit tests, design check, link check) |

## The study tools (`src/ows/`, `scripts/`, `frontends/`)

| File | What it does |
|---|---|
| `scripts/fetch_data.sh` | downloads the open sources into `data/raw/` and builds `data/ows.sqlite` (not in git) |
| `src/ows/build.py` | builds the database from STEPBible TAGNT and TAHOT, the BSB and the unfoldingWord ULT and UST alignments |
| `src/ows/api.py` | the query layer: lemma, concordance, interlinear verse, translation wheel |
| `src/ows/server.py` | a small JSON API on 127.0.0.1 (`PYTHONPATH=src python3 -m ows.server 8765`) |
| `src/ows/guide.py`, `passage.py`, `filters.py`, `factbook.py`, `hebrew.py` | the passage guide, grammar highlighting, factbook and Hebrew study |
| `scripts/export_*.py` | turn the database into the data each page inlines |
| `scripts/build_site.py` | builds the whole public site into `site/` |
| `scripts/ship_site.py` | `make stage` (staging copy, noindex) and `make ship` (live, with a smoke test of every permanent link and rollback) |
| `scripts/dialect_pages.py` | puts a run's labelled `HANDOVER.json` on the languages pages, only if the gate let it out |
| `scripts/mts_preview.py`, `scripts/bench_section.py` | MTS text and BB numbers on the site; both switched off (`SHOW`, `SHOW_BENCH_RESULTS`) |

## The translation system (`mts/`)

Stages before any drafting:

| File | Stage | What it does |
|---|---|---|
| `mts/meaning.py` | a, b | Greek source in NA28 or Byzantine order (`--base Byz`), variants, and the meaning layer per word |
| `mts/build_context_notes.py` | b | builds `mts/context_notes.json` from unfoldingWord notes, words and word links, MACULA and OpenBible cross references, each with its source |
| `mts/passage_context.py` | b2 | the passage in its setting: scene, people and places, repeated words, images, connections, questions; `slim_open` gives the version without share-alike notes |
| `mts/guides/` | b2 | one local guide per region (facts a commentator may use, each with a source) |
| `mts/profiles/`, `mts/dialects/` | c | reader profiles, and per dialect a reference where every feature has a source, plus markers for mixing |
| `mts/keyterms/ja.json` | | key terms per edition; each term says whether a person decided it |

The pipeline:

| File | What it does |
|---|---|
| `mts/roles/roles.json` | the 14 roles: version, inputs, what each must not see, output shape, stop rule |
| `mts/roles/*_v1.md`, `drafter_v2.md` | the versioned prompt of each role |
| `mts/pipeline.py` | `new`, `prepare`, `record`, `check`, `decide`, `verify`, `status`. Builds each prompt from exactly its listed inputs (`build_prompt`), checks the answer (`answer_problems`), logs both (`record`), runs the script role (`check`, `script_findings`), and records what people decided (`human_decisions`, `decide`, `settled_disagreements`) |
| `mts/run_report.py` | turns a run into `REPORT.md`, `SHEET.html`, `HANDOVER.json`, `DRAFT.usfm`, `bench.jsonl` and `numbers.json`; holds the `gate` and the copy check against existing texts (`copied_text`) |
| `mts/review.py` | the review sheet a named person fills in per verse, and its import |
| `mts/family_pages.py` | the reading-aloud marking sheet and the everyday-sentences page for speakers |
| `mts/usfm.py` | writes a draft as USFM for Paratext and other Bible tools, and reads it back |
| `packages/numbers-names/` | the number and name checks of the script role, as a library that works alone |
| `mts/planted_errors.py` | breaks a finished draft on purpose, one thing at a time, to measure what the script role catches |
| `mts/check_word_order.py` | measures how well the Greek order is rebuilt against printed texts |
| `mts/render.py` | the older single-call drafting path through the Claude API; the pipeline reuses its helpers (`slim_stage_b`, `key_terms`, `validate`, `parse_json_reply`) and never calls `call_claude` |

## The benchmark (`bench/`)

| File | What it does |
|---|---|
| `bench/text/targets/*.json` | one file per text: name, licence, scope, whether its text may be published, where the text is |
| `bench/text/engine/importers.py` | turns open texts into JSONL under `data/bench-texts/` (not in git) |
| `bench/text/run.py` | `python3 -m bench.run ID` or `--all`: runs every dimension and writes `bench/text/results/` |
| `bench/text/engine/readability.py` | English and Japanese readability, every rule written out in `bench/RUBRIC.md` |
| `bench/text/engine/faithfulness.py` | verse coverage, marked additions, alignment coverage, length outliers per Greek word |
| `bench/text/engine/dialect.py` | mixing pointers by kind, and naturalness from speakers only, tied to the wording by `text_sha` |
| `bench/text/engine/passage_checks.py` | per-passage questions from `bench/groundtruth/passages/` |
| `bench/text/engine/review.py` | the human sheets for the creed and cross checks, and their import |
| `bench/text/compare.py` | chrF closeness between texts on one passage, scores only |
| `bench/groundtruth/` | creeds, cross checks, context markers and passage checks the engine checks against |

## Tests

`tests/test_mts_*.py` and `tests/test_bench_*.py` cover the pipeline, the gate, the context builder, the Nagoya pilot
and the dialect benchmark. Tests that need the downloaded data skip when it is not there, so `make check` on a fresh
clone runs fewer tests than on a machine with `data/`.
