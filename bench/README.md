# Biblical Benchmark (BB)

One family, two benchmarks (Kentaro's decision, 2026-11-25), sharing one ground-truth layer:

- **BB-Text** (`text/`): rates Bible translations verse by verse on six dimensions, side by side, never as one
  total: readability, usability, preservation of original context, target context, possible heresy (human review only)
  and faithfulness.
- **BB-Screen** (`screen/`): rates screen adaptations (films, series) scene by scene: scripture share, invented
  share, conflicts, chronology, share of Jesus's speech that is Gospel text. Planned; its schema is being written in
  the hub (see `screen/README.md`).

Shared by both:

- `groundtruth/`: creed checkpoints, offense-of-the-cross checks, context markers, the passage sample,
  versification. The same items, the same answer labels and the same human-review design for text and screen.
- `FORMAT.md`: the verse reference format (STEPBible codes, `Jhn.1.1`, KJV versification) and the BB-Text input
  format.
- `RUBRIC.md`: every dimension, how it is measured, what is automatic and what is human-rated, how to re-run.

BB-Text layout: `text/engine/` (importers, scorers, review sheets; Python, stdlib only but for chrF, which is sacrebleu), `text/targets/` (metadata),
`text/results/` (scores and verse references only; `summary.md` is the table), `text/data/` (reference lists),
`text/reviews/` (human answers, when people give them).

Run BB-Text:

    scripts/fetch_data.sh                                     # open sources into data/raw, data/ows.sqlite
    python3 -m bench.text.engine.importers                    # data/bench-texts/<id>.jsonl (gitignored)
    python3 -m bench.run --all                                # bench/text/results/
    python3 -m bench.text.engine.review kjv web bsb --set creeds   # review sheet for people to answer
    python3 -m bench.text.engine.review --import filled.csv --dry-run   # check a filled sheet, then without --dry-run to record it
    pip install -r bench/requirements.txt                     # sacrebleu, only for the two comparisons below
    python3 -m bench.text.compare bsb web kjv --passage Jhn.3.16-21 --texts DIR [--texts DIR2]   # chrF of each text against each other, scores only
    python3 -m bench.text.wide --texts DIR [--texts DIR2]   # the same, plus readability and length per Greek word, on the ten passages of groundtruth/passages-wide.json

The importer reads `data/raw` and `data/ows.sqlite` by default; `--raw`, `--db` and `--jpnm` point it elsewhere
(read only). The runner reads texts from `data/bench-texts/`, or from `--texts DIR` / `BB_TEXTS=DIR` (for example
the private folder outside the repo where copyrighted texts are kept).

Which text each id is scored from (`text_source` in its metadata): bsb, ult, ust, web, kjv, kougo, bungo and jpnm
from this repo's importer (canonical: reproducible from `scripts/fetch_data.sh`); asv, net and stepano from the hub's
`tools/oss_bb/fetch.py` private folder; the MTS pilot ids from the mts-pilot branch. The hub folder also holds its own
copies of the importer ids with different versification handling; do not point `data/bench-texts` at it for those
ids, or the same id scores a different text.

Licensed versions (NLT through API.Bible; why not ESV or NIV): `docs/bench/licensed-versions.md`.

Texts of targets never enter git: `data/bench-texts/` is gitignored, and results carry no verse text (a test checks
this).

Engine 0.2.0 (2026-11-28) adds: Japanese run features (Tateisi, Ono and Yamada 1988), Greek-side pointers for
faithfulness (unlinked content words, bracketed additions, length outliers), the review-sheet import, and
`scripts/bench_section.py`, a draft-numbers section for the Translation Benchmark page that is switched off
(`SHOW_BENCH_RESULTS = False`). `RUBRIC.md` lists what each dimension measures today, what is human only, and what was
searched and reused.

Engine 0.3.0 (2026-12-04) adds what a text in a home language needs (`RUBRIC.md`, "Texts in a home language or dialect"): passage checks that one
person answers for that text and for a standard text, naturalness answered by speakers only (`engine/dialect.py`, `text/ratings/`), and pointers
to forms of another place or of caricature. No total and no naturalness number is computed. Results of other targets were not rerun.

Ten passages (2026-12-05): `groundtruth/passages-wide.json` lists ten passages that each test something different, most of them from published
test sets and lists of hard cases, and `text/wide.py` scores the open texts and the machine drafts on them with the scorers above. Results:
`text/results/wide/`; the reading of them: `docs/bench/results-2026-12.md`.
