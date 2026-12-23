"""chrF: how close the wording of a text is to a reference text, from sacrebleu.

Method: Popovic, M. (2015), "chrF: character n-gram F-score for automatic MT evaluation", WMT 2015, as sacrebleu's CHRF computes it
with its defaults (Post 2018, https://github.com/mjpost/sacrebleu, Apache-2.0): character orders 1 to 6, beta 2, whitespace removed,
case kept, statistics summed over all verses.

Only `bench.text.compare` and `bench.text.wide` need it (pip install -r bench/requirements.txt); the benchmark itself uses the
standard library alone. Until 2026-12-23 this file was our own copy of the formula; the numbers are the same (bench/RUBRIC.md).

A chrF score says how close two wordings are on the surface. It is not a quality score: a faithful translation can
score low against a reference that chose other words.
"""


def chrf(pairs):
    """pairs: iterable of (hypothesis, reference) strings, one per verse. Returns a corpus chrF in 0..100."""
    try:
        from sacrebleu.metrics import CHRF
    except ImportError:
        raise SystemExit('Comparing texts needs sacrebleu: pip install -r bench/requirements.txt') from None
    pairs = list(pairs)
    if not pairs:
        return 0.0
    return round(CHRF().corpus_score([h for h, _ in pairs], [[r for _, r in pairs]]).score, 2)
