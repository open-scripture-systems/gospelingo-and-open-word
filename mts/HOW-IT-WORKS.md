# How the translation system (MTS) works

An experiment. The live site shows only its labelled dialect drafts ([docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md)).

A passage goes through four preparation stages, then through separate roles that draft it and check each other. Each
role gets only the inputs listed for it in `mts/roles/roles.json`, writes JSON in a fixed shape, and stops. The script
`mts/pipeline.py` builds every prompt, checks every answer and logs both; it calls no model itself, so the roles are run
by the project's own agents and any answer can be replayed against the log.

```mermaid
flowchart TD
  A["Stage a: Greek source, Byzantine order by default, words from STEPBible TAGNT. mts/meaning.py"]
  B["Stage b: meaning layer and sourced notes. mts/meaning.py, mts/build_context_notes.py"]
  B2["Stage b2: the passage in its setting, plus a local guide per region. mts/passage_context.py, mts/guides/"]
  C["Stage c: reader profile and dialect reference. mts/profiles/, mts/dialects/"]
  P["Translators' preface and key terms. mts/TRANSLATORS-PREFACE.md, mts/keyterms/ja.json"]

  R1["1 source-reader: writes the source brief"]
  R2["2 drafter v2: writes the draft"]
  R3["3 shape-and-terms: a script, not a model"]
  R4["4 back-translator: blind, sees the draft text only"]
  R5["5 accuracy-checker: draft against the Greek"]
  R6["6 doctrine-reader: draft against the checkpoints"]
  R7["7 dialect-checker: mixing and caricature"]
  R8["8 adversarial-reader: blind, retells what a listener hears"]
  R9["9 editor: may change, need not"]
  R10["10 recheck: a fresh model reader compares each change with the Greek"]
  GATE{"Gate in mts/run_report.py"}
  OUT["REPORT.md, SHEET.html, DRAFT.usfm, bench.jsonl, HANDOVER.json"]
  HUM["11 person: the project's owner, speakers, a reader of Greek"]
  R14["14 recheck-person: a fresh model reader checks a person's wording against the Greek"]

  A --> B --> B2 --> C
  P --> R2
  C --> R1 --> R2 --> R3
  R3 --> R4 & R5 & R6 & R7 & R8
  R4 --> R5
  R4 & R5 & R6 & R7 & R8 --> R9 --> R10
  R9 -- "the script role runs again on the edited text" --> R3
  R10 --> GATE
  GATE -- "open: may be shown, labelled a machine draft" --> OUT
  GATE -- "withheld: ids and refs only, no text" --> OUT
  OUT --> HUM
  HUM -- "pipeline.py decide" --> R14 --> GATE
  HUM -- "script role runs again after a person" --> R3
  HUM -. "a decision is fixed in every later prompt" .-> R2
```

What the boxes do not show:

- **What each role may not see.** The source-reader and the drafter get the Greek word data and the passage facts only
  in their open form (`stage_b_open`, `context_open`), without the CC BY-SA notes and without any existing Bible; the
  editor gets `stage_b_open` too. The commentator writes beside an existing open Bible, so it sees that text
  (`open_standard_text`) and the notes it may cite (`sourced_notes`), with `stage_b_open` for the Greek. The
  back-translator sees the draft text and nothing else; the adversarial reader sees the draft text and the reader
  profile.
- **People outrank every role.** A wording counts as fixed only when someone said yes to how it sounds and someone to
  what it means (`pipeline.human_decisions`). A change made by a person counts as a no to the old wording. A wording a
  person chose after a run (`pipeline.decide`) is settled only after recheck-person says it is better or the same.
- **The gate** (`run_report.gate`) keeps `HANDOVER.json` withheld while a person or people said stop, while a run is a
  planted-error test, while the dialect checker found a form of another place, a meaning unit is missing, a major
  accuracy or doctrine finding is open, the recheck called a change worse, or a person's decision has not been rechecked.
- **A second product, the commentary.** Roles 12 (commentator) and 13 (commentary-checker) write notes beside an
  existing open Bible instead of a new text. Only notes that the checker finds supported by a named source are kept.
- **Every run is a folder** under `mts/pilot/runs/`: `run.json`, `prompts/`, `outputs/`, an append-only `log.jsonl`
  with the `sha256:` of every prompt and answer, `refused/` for answers that failed the shape check, `audit.json` and
  `person.json`. `python3 -I mts/pipeline.py verify RUN` rebuilds every prompt and compares.
