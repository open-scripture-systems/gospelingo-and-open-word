# Redemptive design principles

Open Scripture Systems makes free tools for people who are learning to read, speak and share God's word. The tools
should treat those people the way Jesus treats people: they serve, they tell the truth, they let people rest, and they
send people toward each other and toward God, not toward the screen. This page says what that means for the code, and
how each principle is checked.

Every pull request answers the checklist in `.github/pull_request_template.md`, which follows this page. What a script can
check runs in `make check` (`tests/test_redemptive_design.py`). What needs judgment stays with the person who reviews.

Scripture is cited by reference, with a short gist in our own words. Read each passage in its context.

## Where these come from

| Source | What we took from it |
|---|---|
| FaithTech, the Create Cycle, https://www.faithtech.com/create | Four rhythms for building: **Lament** (take the real pain seriously before building), **Discern** (seek wisdom before choosing a response), **Build** (pray, prototype, pause), **Steward** (tend what was released and examine its effects). |
| James Kelly (FaithTech) with Steve Mason, "What is Redemptive Technology?", LETU podcast, 2026-02-25, https://www.letu.edu/podcast/redemptive-technology.html | Reckless technology ("I win, you lose"), responsible technology (mutual benefit) and redemptive technology ("I sacrifice, you win"), which forms people rather than exploiting them and measures depth of impact, not user count. The three-way framing is from this interview, not from a FaithTech document we could read. |
| FaithTech Playbook, https://faithtech.com/playbook | "A way of building technology that redemptively changes the world while transforming those who build it." |
| Praxis, "What is redemptive entrepreneurship?", https://www.praxis.co/redemptive-entrepreneurship | Exploitative, ethical and redemptive ways to build; redemptive operations bless people rather than use them as resources. |
| Andy Crouch, *The Tech-Wise Family* (2017); the ten commitments as excerpted by Cru, https://www.cru.org/train-and-grow/life-and-relationships/parenting/how-to-become-a-tech-wise-family.html | "Technology in its proper place helps us bond with the real people we have been given to love." A rhythm of work and rest: one hour a day, one day a week, one week a year with devices off. |
| Center for Humane Technology, the seven principles, https://www.humanetech.com/humane-product-design | Design for genuine thriving, not convenient imposters such as raw engagement; respect human psychology, do not exploit it; technology should help people understand each other. |
| Neil Postman, "Five Things We Need to Know About Technological Change" (1998), https://www.cs.ucdavis.edu/~rogaway/classes/188/materials/postman.pdf | Every technology has a price, and the price falls on someone. Ask who pays. |
| Jacques Ellul, *The Technological Society* (1954), https://en.wikipedia.org/wiki/The_Technological_Society | Efficiency is a means. When it becomes the goal, people become the means. |
| W3C, WCAG 2.2, https://www.w3.org/TR/WCAG22/ | The accessibility floor (AA). |
| FTC staff report, *Bringing Dark Patterns to Light* (2022), https://www.ftc.gov/system/files/ftc_gov/pdf/P214800%20Dark%20Patterns%20Report%209.14.2022%20-%20FINAL.pdf | The common deceptive patterns: false urgency, hidden costs, hard exits, nagging. |

We credit these groups for their ideas. This page does not speak for any of them.

## The principles

### 1. Serve the person, not the number

Jesus came to serve, not to be served (Mark 10:45); each of us looks to the good of others (Phil 2:3-4).
A tool succeeds when a person can read, understand or share a passage they could not before, not when they open the app
more often. (Kelly: depth over scale. CHT: genuine thriving, not engagement. Ellul.)

- No points, XP, levels, leagues or leaderboards. A lesson ends with what the learner can now read.
- No metric of time-in-app or opens as a goal. We keep no such metric at all.
- **Checked:** the copy rule in `make check` refuses leaderboard, XP and league words in the interface.

### 2. Rest is built in, and nobody is shamed

God gave a day of rest (Exod 20:8-10), and it was given for people's good (Mark 2:27); Jesus offers rest to the weary
(Matt 11:28). (Crouch: a rhythm of work and rest. CHT: respect psychology, do not exploit it. FTC: nagging.)

- The learner chooses the minutes a day. The app says when today's part is done and lets them stop.
- No streak that is lost, no "you missed a day", no "don't break the chain", no countdown, no guilt. A return is met with
  "Welcome back."
- No reminders or push notifications that pull a person back. The tool waits to be opened.
- Review comes in small sets, never a wall of overdue work.
- **Checked:** the copy rule refuses streak, loss and urgency phrases in English and Japanese; no page may ask for
  notification or push permission.

### 3. Every word true

Speak the truth in love (Eph 4:15); God delights in people who deal truthfully (Prov 12:22); no deception, only the
plain truth (2 Cor 4:2).

- No false urgency, no fake scarcity, no inflated numbers of users or verses.
- Never say "reviewed" or "human translated" where it is not true; say nothing instead. The one status label is Draft,
  used only as `design/README.md` (principle 2) defines it.
- Credits and licence lines stay as each licence asks. A privacy line says exactly what is sent and to whom.
- If anyone asks how something was made, the answer is honest.
- **Checked:** `tests/test_no_ai_labels.py` holds the label rule; the copy rule refuses urgency phrases; the reviewer reads
  every new claim against what exists.

### 4. Steward what people entrust to us

Faithful with little, faithful with much (Luke 16:10); treat others as you would want to be treated (Luke 6:31).

- No accounts. Progress stays on the device, with a file the learner can save and restore.
- No analytics, trackers, ad scripts or third-party scripts. Forms ask for the least: a note, and an email only if the
  person wants a reply.
- **Checked:** `make check` refuses known tracker and analytics hosts, and any script or stylesheet loaded from another
  site. The web fonts are the site's own copies (`frontends/fonts`), so no font host sees a visit.

### 5. Protect the vulnerable

Jesus warns most sternly against causing little ones to stumble (Matt 18:6); speak up for those who cannot speak for
themselves (Prov 31:8-9).

Some learners are children, some are new to faith, and some live where faith is risky.

- Nothing public about a learner: no profiles, no shared progress, no social feed.
- Nothing that tricks a child or a newcomer into a choice: no pre-ticked boxes, no hidden costs, no hard exits.
- Everything is free, so no one is priced out.
- **Checked:** the copy and tracker rules above; the reviewer asks "who could be hurt by this, and how?"

### 6. Open to every body

Invite the poor, the disabled and the blind to the feast (Luke 14:13); put no obstacle in front of the blind
(Lev 19:14).

- English, Japanese and larger text from the top right of every page (`design/README.md`).
- WCAG 2.2 AA contrast in both themes, keyboard access with a visible focus ring, 44 pixel targets, no sideways scroll
  from 320 to 2560 pixels, a text alternative for every image, and motion that stops when the device asks for reduced
  motion. Works on an old phone and offline where it can.
- **Checked:** `scripts/check_design.py` and `tests/test_design.py` (controls, tokens, contrast); `make check` also refuses
  an image without `alt` and an animation in a file that does not honour `prefers-reduced-motion`; `make stage` runs the
  layout check at nine widths.

### 7. Toward people, not away from them

Spur one another on to love and good deeds, and keep meeting together (Heb 10:24-25); two are better than one
(Eccl 4:9-10). (Crouch: technology in its proper place helps us bond with the real people we have
been given to love. CHT: shared understanding.)

- A tool sends people to read with a friend, to a local church, to a translator or a teacher. It never presents itself as
  a replacement for them.
- Our tools stand beside the translations churches trust; they do not compete with them.
- **Checked:** by the reviewer, from the pull request checklist.

### 8. Lament, discern, build, steward

Building is in vain unless the Lord builds (Ps 127:1); count the cost before you build (Luke 14:28). (FaithTech
Create Cycle. Postman: every technology has a price.)

- **Lament:** a new tool or feature starts from a real need of real people, named in the pull request.
- **Discern:** say what was chosen not to build, and who pays the price of what was built.
- **Build:** through the one release path (`make stage`, then `make ship`).
- **Steward:** after a release, look at what it did. Remove what harms, even if it is popular.
- **Checked:** the pull request checklist asks each question.

## What we already practice (audit, 2026-12-10)

Read from the source on main and the live site on 2026-12-10.

| Principle | Evidence |
|---|---|
| 1 | The learning app ends a lesson with "what you can now read, not points" (`frontends/learn/index.html`); no points, XP or leaderboards anywhere in the interface. |
| 2 | Days in the Word is a running total that never resets ("Every day you have read is counted."); "You are done for today. Come back tomorrow, or go on if you like."; "Welcome back." after time away; the learner picks the minutes; review runs 12 at a time (`reviewLesson`); no Notification or Push API in any page. |
| 3 | `tests/test_no_ai_labels.py`; Draft labels only on unreviewed courses; the feedback form's privacy line says what is sent and that Google receives it. |
| 4 | No accounts; progress in `localStorage` only, with save and restore to a file; no ads and no tracker; page visits are counted with Cloudflare Web Analytics, which uses no cookies or local storage (Kentaro, 2026-12-15); the feedback form sends a note, the page name, its language, and an email only if written, with `credentials: 'omit'` and no referrer. |
| 6 | EN / JA / larger text on every page (`check_design.py`); contrast tested in both themes; every image on the live home, learn, join, why, lessons and workspace pages has `alt`; `prefers-reduced-motion` in the tokens and in every file that animates. |
| 7 | The home page mission: tools that stand beside the translations churches trust; lessons point to talking about the Gospel with a friend. |

## Known gaps

None open. The three found in the audit of 2026-12-10 were closed in the next release:

1. **Days in the Word** is now a running total of the days with a finished lesson (`daysInWord` in
   `frontends/learn/index.html`). A day off takes nothing away and nothing resets it; the line under it says only
   "Every day you have read is counted."
2. **Google Fonts.** The fonts are the site's own copies (`frontends/fonts`, made by `scripts/fetch_fonts.py` from the same
   SIL Open Font License files), so no font host sees a visit. The tracker check allows no outside stylesheet at all.
   Japanese text uses the reader's own system fonts (Hiragino, Yu, Noto), as the tokens already named first.
3. **The review count on the home screen** shows at most one set of 12 ("12 ready to review today"), never the whole
   number waiting after a break (`REVIEW_SET`), in the learning app and in Gospel Japanese.
