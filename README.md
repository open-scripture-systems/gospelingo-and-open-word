# Gospelingo and Open Word

Two free websites: one for looking behind the words of a Bible translation, one for learning a language with Bible verses. They work in the browser, with no ads, nothing to install and no account needed.
Both are in beta: they work, and they are not finished.

| | What you do there | Try it |
|---|---|---|
| **Open Word** | Read a Bible, tap a word, and see the Greek or Hebrew word behind it, how it is used elsewhere, and other translations beside it. | [Open John 3:16](https://open-scripture-systems.github.io/workspace/?lang=en&ref=Jhn.3.16&links=1) |
| **Gospelingo** | Learn a language with short lessons made of Bible verses. | [Start a lesson](https://open-scripture-systems.github.io/learn/) |

The Bible was written in Hebrew, Aramaic and Greek. A translation has to choose one word where the original may say more, and Open Word lets you look. Here a reader
tapped "world" in John 3:16:

<img src="docs/images/open-word-john-3-16.png" width="300" alt="Open Word on a phone: John 3:16 in English. The word world is marked, and a card names the Greek word behind it, kosmos.">

The menus are in English, Spanish, Chinese, French and Japanese: press the globe at the top right. Smaller study tools are on [the tools page](https://open-scripture-systems.github.io/tools/).

## How far each language is

- **Open Word** links words to the Greek and Hebrew in English, Chinese, French, Japanese, Spanish and Urdu Bibles. The English links come from the
  publisher of that translation, the Berean Standard Bible. The others were matched by programs and still have mistakes; [this page](data/text-links/README.md) says how
  they were made and what a sample showed. The Japanese ones cover the New Testament only.
- **Gospelingo** teaches Japanese, Spanish, Mandarin Chinese and Urdu. Japanese is the furthest along. The other three are drafts that no native speaker has
  checked yet.

## How you can help

- **You speak Spanish, Chinese or Urdu well:** read a lesson and say what sounds wrong. No account is needed.
  [Spanish](https://open-scripture-systems.github.io/learn/check/?lang=es&course=es), [Chinese](https://open-scripture-systems.github.io/learn/check/?lang=zh&course=zh),
  [Urdu](https://open-scripture-systems.github.io/learn/check/?course=ur)
- **You found a mistake or have an idea:** [open an issue](https://github.com/open-scripture-systems/gospelingo-and-open-word/issues), or press Feedback on any page.
- **You write code:** the pages are plain HTML and JavaScript, built with Python 3. `scripts/fetch_data.sh` gets the open data (about 120 MB), then `make pages preview`
  shows the whole site on your computer. The rest is in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## Where things are

Three folders hold most of what the websites use:

- [`frontends/`](frontends): the pages. `learn` is Gospelingo, `workspace` is Open Word.
- [`scripts/`](scripts): the programs that build the pages from open Bible data, test them and publish them.
- [`data/`](data): the data we keep here, such as [which word translates which](data/text-links/README.md).

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) shows the whole system in one picture and says what the live site really uses. The folders `mts`, `bench` and
`research` are experiments. To take one part for your own project, read [docs/REUSE.md](docs/REUSE.md).

## Licence and sources

The code is free to use under the [MIT licence](LICENSE). The Bible texts and dictionaries belong to others and keep their own licences: [NOTICE.md](NOTICE.md) lists each one,
and so does [the sources page](https://open-scripture-systems.github.io/sources/).

Made by volunteers of [Open Scripture Systems](https://open-scripture-systems.github.io/). Not connected with any Bible publisher or Bible software company.
