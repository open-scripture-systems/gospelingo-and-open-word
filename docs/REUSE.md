# Take only the part you need

Each part below works without the rest of this repository. Code is MIT; data keeps its own licence, named in the row.
Take one folder (a few files, not the whole history):

    git clone --depth 1 --filter=blob:none --sparse https://github.com/open-scripture-systems/gospelingo-and-open-word ows
    cd ows && git sparse-checkout set FOLDER

| Part | What you get | FOLDER, or how to install | Licence |
|---|---|---|---|
| [numbers-names](../packages/numbers-names/) | A Python library: does a translation keep the numbers and names of the Greek New Testament? Japanese now | `pip install "numbers-names @ git+https://github.com/open-scripture-systems/gospelingo-and-open-word#subdirectory=packages/numbers-names"` | MIT; its names table CC BY 4.0 (STEPBible) |
| [Verse questions](../bench/groundtruth/) | JSON lists of what a faithful rendering of a verse must keep: 43 on the creeds, 30 on the cross, 25 on things of the Bible's world. Drafts by an AI tool; no person has reviewed them | `bench/groundtruth` | MIT; Greek and Hebrew notes use STEPBible, CC BY 4.0 |
| [A small concordance](../data/concordance/) | The words English, Spanish, Japanese, Chinese and Urdu Bibles use for each Strong's number in 21 verses. TSV, partly machine-aligned | `data/concordance` | CC BY-SA 4.0 (credits in its README) |
| [Lesson packs](../lessons/) | A template for gospel lessons in any language, and a checker that says in plain words what to fix: `python3 scripts/check_lessons.py lessons/template/pack.json` | `lessons scripts design` | MIT; a pack's Bible text has its own |
| [Design tokens](../design/tokens.css) | Colors (light and dark), type sizes and spacing as CSS variables; contrast is tested. No fonts inside | `design` | MIT |

## Use these, not ours

We looked before we packaged anything (npm, PyPI, GitHub, Hugging Face, 2026-12-23). For these jobs a better library is there already:

| Job | Use | Licence, last release |
|---|---|---|
| Read "John 3:16" in 50 languages, Japanese included | [bible-passage-reference-parser](https://github.com/openbibleinfo/Bible-Passage-Reference-Parser) (npm; we use it); in Python [pythonbible](https://pypi.org/project/pythonbible/) | MIT, 2026-08; MIT, 2026-01 |
| When to review a card again | [ts-fsrs](https://github.com/open-spaced-repetition/ts-fsrs) (we use it) | MIT, 2026-11 |
| Which wrong answers to offer, from easy to hard | [quiz-difficulty](https://github.com/kvadney-insomniac/quiz-difficulty) (we use it) | MIT, 2026-12 |
| Closeness of two translations (chrF, BLEU) | [sacrebleu](https://pypi.org/project/sacrebleu/) (we use it) | Apache-2.0, 2026-01 |
| Readability | [textstat](https://pypi.org/project/textstat/); Japanese: [jreadability](https://pypi.org/project/jreadability/) | MIT, 2026-02; MIT, 2025-10 |
| Read and write USFM | [usfm-grammar](https://pypi.org/project/usfm-grammar/) | MIT, 2026-12 |
| Does a checker catch planted mistakes? | [CheckList](https://github.com/marcotcr/checklist) | MIT, 2021-05 |
| A Bible passage on a web page | [bible-sdk](https://github.com/cameronapak/bible-sdk) (npm `@faith-tools/bible-sdk`) | MIT-0, 2026-12 |
| Which Greek or Hebrew word is behind a word | data: [bcv-commons part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments), [Clear-Bible Alignments](https://github.com/Clear-Bible/Alignments) | CC BY 4.0; per text, see there |

This repository still has small versions of its own for several of these jobs. They are not offered as parts.

## Next: tap a word, see the Greek or Hebrew

The part most likely to be useful to others, and not ready: today it is spread over the Study Workspace. The interface we plan is in
[WORD-LINKS-INTERFACE.md](WORD-LINKS-INTERFACE.md). If you would use it, open an issue.
