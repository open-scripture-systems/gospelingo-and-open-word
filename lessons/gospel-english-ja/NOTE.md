# Note on this pack

English for Japanese speakers, built around a first conversation about Jesus. The learning app builds its English course
for Japanese speakers from this pack (`scripts/learn_pack.py`, `EN_PACK`). It is open to correction.

**A mirror of the Japanese pack.** It has the same five lessons (hello, open, questions, good-news, pray) and the same phrase
ids, in the same order, as `frontends/gospel-japanese/lessons.json`, so the app can reuse its conversations by phrase id. Each
phrase is the English a person would say, and its meaning is in Japanese. Where the Japanese pack's Japanese already says
the same thing, the meaning reuses it. Two phrases changed to fit a Japanese learner: `amerika-kara` is "I'm from Japan.",
and `konnichiwa` is "Hi there." so the order exercise has at least two parts. "I'm Sam." keeps the sample name; the lesson
note says to put your own name in its place.

**Meanings in Japanese.** The format says meanings are in English, because the other packs are for English speakers. This
pack adds `"meaning_language": "ja"` to say its meanings are Japanese; `scripts/check_lessons.py` accepts that field.

**English.** The English is simple everyday English. Every `checked_by` is empty: no English speaker has marked a phrase
yet.

**No katakana line.** `pronunciation` is `""`. A katakana spelling of English teaches Japanese sounds in place of English
ones (there is no katakana for the English r and l, th, or final consonants), so the Listen button, which uses the device's
English voice (`en-US`), teaches the sound better.
