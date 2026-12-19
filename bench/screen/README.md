# BB-Screen (planned)

Rates screen adaptations of Scripture (The Chosen; Angel Studios' The Book of Acts / Testament) scene by scene.
No rating is implemented here yet. The scene data is here and is shown by the Screen Guide, one of the site's tools
(`screen-guide/`, page `frontends/home/screen-guide.html`). The page says it is not affiliated with the makers of the series.

`data/`: one file per work and season (`the-chosen-s1.json` to `-s6.json`, `testament-s1.json`), copied from the hub
with `python3 scripts/export_screen_guide.py --sync <hub>/docs/research/oss-bb` (the hub's working notes are left out).
The hub stays the place they are edited; run the sync again after a change there. `build_site.py` turns them into
the small files the page fetches (`scripts/export_screen_guide.py`), and `tests/test_screen_guide.py` checks that every
season and scene is kept.

Copyright rules for this data (2026-12-14): descriptions are our own short factual summaries with Bible references; no
dialogue is quoted (a line a series adds is told in our words); no stills, artwork, subtitles or transcripts; Bible text
only from the Berean Standard Bible and the Freedom Bible. On 2026-12-14, 23 descriptions that sat close to a published
summary, two added lines and twelve notes were reworded here: make the same changes in the hub copy before the next `--sync`.

Jesus's words with a reference are the Berean Standard Bible read from its interlinear tables (`data/raw/bsb.tsv`),
with every quotation mark. Until 2026-12-14 they came from the database table `bsb`, which leaves out the tables'
"End text" column, so 115 sayings had lost closing marks (and four a question mark); they were restored here by
reference, and the sync now reads the tables itself. One Japanese saying (Mark 2:22, scene S3E5-03) differs in
wording from the Freedom Bible file now in `data/raw/jpnm` and was left as it is.

Measures named so far (Kentaro's decision, 2026-11-25): scripture share, invented share, conflicts with the text,
chronology, and the share of Jesus's speech that is Gospel text.

The scene schema and first tallies are being written in the hub (private repository claude-master-index):

- `docs/research/oss-bb/chosen/` (session bb-chosen): `METHOD.md`, `scenes.json`, `tallies.json`, `tally.py`
- `docs/research/oss-bb/testament/` (session bb-angel-acts): `scenes.json`, `build.py`

Shared with BB-Text and not to be duplicated here: `../groundtruth/` (creed and offense-of-the-cross checkpoints),
the verse reference format in `../FORMAT.md`, the common labels (scripture / added / conflicts) and the human-review
design (yes / no / ambiguous / na with a note; a `no` is a question for church discernment, never a verdict).

When the schema settles, the code moves here as `screen/engine/`, with results in `screen/results/` (scene
references and counts only, never dialogue transcripts of copyrighted works).
