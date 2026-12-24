# Meanings of words on the cards, with their source

`meanings.tsv` gives the meaning a word card shows where the word links alone would say something wrong or unclear (a link to
one Greek word can land on a neighbouring English word). One row per word and language: the word as it stands in the verse, the
language of the meaning, the meaning, where it comes from, and a link to that revision of the page.

Three kinds of source, in this order:

- **Wiktionary** (https://en.wiktionary.org, CC BY-SA 4.0), read on 2026-12-24: a sense on the word's own page, or the
  translation table of the English word. Simplified Chinese words are looked up in their traditional form.
- **word links**: the word of the other Bible that stands for the same Greek word (data/concordance).
- **the words of the verse**: the other Bible's own words in the same verse, for a phrase no dictionary lists.

A form is shown with its dictionary word in brackets. No meaning here comes from a language model. A native reader has still
to read them. This folder is adapted from Wiktionary and is therefore CC BY-SA 4.0 itself, apart from the code of this repository.
