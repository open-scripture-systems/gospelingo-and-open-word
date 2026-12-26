# A sample machine translation: John 3:14-21 in Nagoya speech

**DRAFT, NOT SCRIPTURE. A machine draft.** 機械の下書きです。聖書本文ではありません。

The models wrote every word below. No speaker of the Nagoya dialect and no reader of Greek has checked it. A person made
one decision: in 3:19 the project's owner chose 悪だった over 悪かった (2026-12-04), and a fresh model reader with the
Greek (a role, not a person) then judged that change better. Nothing else in it has been decided by a person.

- Run folder: [`mts/pilot/runs/Jhn.3.14-21.ja-nagoya/`](../mts/pilot/runs/Jhn.3.14-21.ja-nagoya/)
- Full report, with the standard text, back-translation and notes beside every verse:
  [`REPORT.md`](../mts/pilot/runs/Jhn.3.14-21.ja-nagoya/REPORT.md)
- The same draft for West Mikawa: [`Jhn.3.14-21.ja-mikawa-west/REPORT.md`](../mts/pilot/runs/Jhn.3.14-21.ja-mikawa-west/REPORT.md)
- How the run was made: [mts/HOW-IT-WORKS.md](../mts/HOW-IT-WORKS.md)

## What went in

| | |
|---|---|
| Greek | Byzantine text (Robinson-Pierpont 2005 order), words as tagged in STEPBible TAGNT (CC BY 4.0) |
| Reader | someone who grew up in Nagoya and uses the local speech with family; the text should sound like a calm person of about 60 speaking seriously at home (`mts/profiles/ja-nagoya.json`) |
| Rules | `mts/TRANSLATORS-PREFACE.md`, key terms in `mts/keyterms/ja.json` (edition `ja-home`) |
| Models | claude-opus-5-5 and claude-sonnet-5-5, run as the project's own agents; no paid API |
| Not given to any drafting role | any existing Bible, and the share-alike notes |
| Date | 2026-12-04 |

## The draft

Words in ［brackets］ are not in the Greek; the drafter added them so a listener knows who "him" is.

| Verse | Machine draft |
|---|---|
| 3:14 | そして、モーセが荒れ野で蛇を高く上げたのと同じで、人の子も、そんなふうに高く上げられなければならん。 |
| 3:15 | それは、［人の子］を信じる人ならだれでも、滅びてまうんじゃなくて、永遠のいのちを持つためだ。 |
| 3:16 | というのも、神さまは、そんなふうに世の中を愛したで、自分の子を、ひとり子を与えたんだ。それは、［そのひとり子］を信じる人ならだれでも、滅びてまうんじゃなくて、永遠のいのちを持つためだ。 |
| 3:17 | というのも、神さまが自分の子を世の中に送ったのは、世の中をさばくためじゃなくて、世の中が、［神さまの子］を通して救われるためだ。 |
| 3:18 | ［神さまの子］を信じる人は、さばかれん。でも、信じとらん人は、もうさばかれとる。神さまのひとり子の名前を、信じとらんからだ。 |
| 3:19 | そのさばきというのは、こういうことだ。光が世の中に来とる。そして、人々は、光よりも闇のほうを愛した。その人たちの行いが、悪だったからだ。 |
| 3:20 | なぜかと言うと、悪いことをしとる人はだれでも、光を憎むからだ。そして、自分の行いが暴かれんように、光のほうには来ん。 |
| 3:21 | でも、真理を行う人は、光のほうに来る。それは、その人の行いが、神さまにあって行われたものだと、はっきり見えるようになるためだ。 |

The standard text laid beside it in the report is the フリーダム・バイブル (Japanese Freedom Bible, public domain). No
role saw it while drafting or checking.

## What the checking roles did

| | |
|---|---|
| Meaning units in the Greek | 38; the first draft kept 35 and changed 3 |
| Findings by the checking roles | 87 (back-translator 22, dialect-checker 19, doctrine-reader 18, accuracy-checker 14, adversarial-reader 12, script 2) |
| What the editor did with them | 8 fixed, 26 not a problem, 53 left as questions for people |
| Verses the editor changed | 2: 3:16 くれた to 与えた, and 3:17 joined into one sentence; a fresh model reader (not a person) called both better |
| Open disagreements | 12 (D1 to D12 in the report); one, D10 in 3:19, a person has since decided, so 11 questions stay for people |
| Key-term places kept | 54 of 54 |
| Negatives: Greek and final draft | 8 and 8 |
| Dialect forms | 15, of which 14 have a published source and 1 does not (暴かれんように) |
| Longest run of characters shared with an existing Japanese Bible | 10 (with the Kougo-yaku); two published Bibles share 11 with each other |

These numbers count what the roles wrote. They are not a score: a careful draft with a strict checker has more findings
than a weak one with a lazy checker.

## What this sample does not show

- **That the speech is right.** Only a speaker can say whether it sounds like home or like an imitation. The report
  lists four places where it may sound put on, such as 滅びてまう on a heavy word, and asks a speaker about each.
- **That it is better than one good prompt.** That comparison has not been run.
- **Independent checking.** Every model role is a Claude model. They share training and can be wrong together.
- **An unknown passage.** John 3:16 is famous. The back-translator said it recognised the text, so its back-translation
  is weaker evidence than it would be for a passage it did not know.

To mark the draft, a speaker uses the one-page sheet in the run folder (`SHEET.html`), which keeps each answer tied to
the exact wording it answered.
