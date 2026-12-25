# How the benchmark (BB) works

An experiment. The live site explains it but shows no results ([docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md)).

BB rates finished texts, a published Bible or an MTS draft, on six dimensions. It never adds them into one total: each
dimension is reported apart, a dash means not measured, and the human parts are reported as unrated until a person
answers.

```mermaid
flowchart TD
  T["bench/text/targets/*.json: one file per text, with licence and scope"]
  IMP["bench/text/engine/importers.py: open texts into data/bench-texts/, not in git"]
  MTSR["MTS run: bench.jsonl, written by mts/run_report.py"]
  RUN["bench/text/run.py: python3 -m bench.run ID"]
  D1["1 readability: readability.py"]
  D2["2 usability: run.py, from the target file"]
  D3["3 original context: 25 context markers"]
  D4["4 target context: archaic forms, and for dialect texts mixing pointers. dialect.py"]
  D5["5 possible doctrinal error: human answers only. review.py, groundtruth/creeds.json, cross.json"]
  D6["6 faithfulness: coverage, additions, alignment, length outliers. faithfulness.py"]
  PC["Passage checks: units, repetition, images, listener questions. passage_checks.py"]
  NAT["Naturalness: speakers only, tied to the exact wording by text_sha"]
  RES["bench/text/results/ID.json, summary.json, summary.md: scores, counts and references, never verse text"]
  CMP["bench/text/compare.py: chrF closeness between texts on one passage, scores only"]
  PEOPLE["People: speakers of the dialect, readers who answer doctrine and passage questions"]

  T --> IMP --> RUN
  MTSR --> RUN
  T --> RUN
  RUN --> D1 & D2 & D3 & D4 & D5 & D6 & PC
  PEOPLE --> NAT --> D4
  PEOPLE --> D5
  PEOPLE --> PC
  D1 & D2 & D3 & D4 & D5 & D6 & PC --> RES
  IMP --> CMP
  CMP --> RESC["bench/text/results/compare/: chrF numbers per passage"]
```

Rules that shape the benchmark (full text in [bench/RUBRIC.md](RUBRIC.md)):

- **No single total.** A text can be easy to read and loose with the Greek; one number would hide that.
- **Naturalness comes from people only.** For a dialect text, a speaker's answer is bound to the wording it answered by
  `dialect.text_sha`, so an answer to an old wording does not count for a new one.
- **Mixing is a pointer, not a score.** `dialect.mixing` counts forms by kind (another place, caricature, respect,
  shared) and shows where they are; a person decides whether it matters.
- **Copyrighted texts are measured only within their licences.** No ESV, NIV or NLT text is in this repo; which of them may
  be scored privately at all is in [docs/bench/licensed-versions.md](../docs/bench/licensed-versions.md), written by another lane.
