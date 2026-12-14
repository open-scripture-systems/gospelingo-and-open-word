# Components

Live examples: `/design/` on the site (source `design/gallery.html`). Styles: `design/components.css`, which the build
puts on every hand-written page. Every class starts with `ows-`. Colors and sizes come only from `design/tokens.css`.

## Header controls (every page, built in)

The build adds the header to every page; never copy it by hand. Markup (`site_parts.CONTROLS`):

```html
<div class="owsctl" data-ows-controls role="group" aria-label="Language and text size">
  <div class="owslang" data-ows-control="lang" translate="no">
    <button type="button" class="owsglobe" aria-expanded="false" aria-controls="owslang-menu" aria-label="EN (English), Language / 言語">
      <svg class="owsglobe-ic" aria-hidden="true">...</svg><span class="owsglobe-cur">EN</span></button>
    <ul class="owslang-menu" id="owslang-menu" hidden>
      <li><button type="button" class="owslang-btn" data-lang="en" lang="en" aria-pressed="true">English</button></li>
      <li><button type="button" class="owslang-btn" data-lang="ja" lang="ja" aria-pressed="false">日本語</button></li>
      <li><button type="button" class="owslang-btn" data-lang="es" lang="es" aria-pressed="false">Español</button></li>
      <li><button type="button" class="owslang-btn" data-lang="zh" lang="zh" aria-pressed="false">中文</button></li>
      <li><button type="button" class="owslang-btn" data-lang="fr" lang="fr" aria-pressed="false">Français</button></li>
    </ul></div>
  <button type="button" class="owsbig-btn" data-ows-control="big" aria-pressed="false">
    <span class="owsbig-glyph" aria-hidden="true">Aa</span><span class="owsbig-lbl">Larger text</span></button>
</div>
```

- Top right of the header on every page and every width. The lint fails a page without it.
- Each button is at least 44 pixels square, has a visible 3 pixel focus ring, and states its state with `aria-pressed`.
- The globe opens the list of languages (`site_parts.LANGS`), each in its own language; the language script marks the
  current one, names the globe for screen readers, and moves focus into the list and back. The text-size script sets
  the label (Larger text, Normal text) and the language layer translates it. `translate="no"` keeps the language names.
- The menu is a column, one language per row of 44 pixels, right edge on the globe's right edge, so five languages
  (or fifteen) fit a 320 pixel screen; the globe shows the short label of the current one (EN, 日本語, ES, 中文, FR).
- A language is in the menu when its strings file is in `frontends/i18n/` (`site_parts.ALL_LANGS` lists the languages
  the site knows; `scripts/i18n_tool.py` checks a file). Each page then also answers at `?lang=<code>` and
  `/<code>/<page>/`, and its head names every language (`hreflang`).
- Faces: Japanese `--ja-sans`, Chinese `--zh-sans` (Simplified; the page gets `lang="zh-Hans"` and the Latin faces stay
  first), Spanish and French the same Archivo and Inter as English. Nothing is downloaded for a language.

## Reading page

`<body class="ows-page">` and `<div class="wrap">`: paper background, ink text, 760 pixel column, 62 character lines.
`.ows-lede` for the opening sentence, `.ows-muted` for secondary text.

## Buttons

```html
<a class="ows-btn ows-btn-main" href="...">Join us</a>
<a class="ows-btn" href="...">Open the study tools</a>
```

- One `ows-btn-main` per screen at most. A link that goes somewhere is an `<a>`; an action on the page is a `<button>`.
- Disabled: the `disabled` attribute (or `aria-disabled="true"` on a link), and say why nearby.
- Group buttons in `<div class="ows-row">`.
- Size: a button is drawn `--ctl` high (44, and 36 on phones up to 600 pixels) with `--ctl-pad` at its sides; its touch
  area is always at least `--tap` (44 by 44). `ows-btn` and `ows-chip` carry the invisible edge that makes up the
  difference; any other control drawn smaller than `--tap` adds the class `ows-hit`. Fields and selects stay `--tap` high,
  because a native control cannot take the edge.

## Cards

```html
<ul class="ows-cards">
  <li><a class="ows-card" href="..."><b>Word Study</b><span>What it helps you do.</span></a></li>
  <li class="ows-card"><b>Title</b><p class="ows-muted">Facts that belong together.</p></li>
</ul>
```

A link card puts the name first and one sentence on what it does; on phones the two stack.

## Verse block

```html
<blockquote class="ows-verse">
  <p lang="ja">初めに言があった。</p>
  <cite>John 1:1, Kougo-yaku (1955)</cite>
</blockquote>
```

- Always a reference and the translation's name in `<cite>`; quote only texts the sources page lists.
- `lang` picks the face: `ja` (Japanese serif), `grc` (Greek), `hbo` or `he` (Hebrew, right to left).
- Words the translation added: `<span class="ows-added">was</span>` (italic and the added color), and say so in a label
  or the cite.

## Original-language word chip

```html
<ul class="ows-chips">
  <li><a class="ows-chip" href="..."><span class="w" lang="grc">λόγος</span><span class="g">word</span><span class="n">G3056</span></a></li>
</ul>
```

The word (with its `lang`), a short gloss, then the Strong's number in mono. A chip is a link to the word's study.

## Labels

```html
<span class="ows-label ows-label-scripture">Scripture</span>
<span class="ows-label ows-label-added">Added</span>
<span class="ows-label ows-label-conflict">Conflicts</span>
<span class="ows-label ows-label-draft">Draft</span>
<span class="ows-label ows-label-beta">Under construction</span>
```

Every label is a word; color only supports it (added also has a dashed border). Use Scripture for Bible text, Added for
words not in the source (a translation's additions), Conflicts where sources disagree, Under construction for Lab pages,
and Draft only for a course or text in another language or a dialect that its speakers have not reviewed yet, inside the
course picker or on that text (design/README.md, principle 2). Never on a project card, never for how something was made.

## Tables

```html
<div class="ows-table-wrap" role="region" tabindex="0" aria-labelledby="heading-id">
  <table class="ows-table">
    <caption>What the table shows</caption>
    <thead><tr><th scope="col">Text</th>...</tr></thead>
    <tbody>...</tbody>
  </table>
</div>
```

A caption always; `scope` on header cells. A wide table scrolls inside its box, never the page, so the box takes
`role="region"`, `tabindex="0"` and `aria-labelledby` naming the heading above it: a keyboard user can then focus it
and scroll it with the arrow keys, and a screen reader names it (WCAG 2.1.1; the pattern is Adrian Roselli's
"Under-Engineered Responsive Tables"). `tests/test_design.py` checks every table box on the group pages. On phones prefer cards
(sources page) when there are more than three columns.

## Select

```html
<select class="ows-select" aria-label="Bible version">
  <optgroup label="Japanese"><option>Kougo-yaku (1954)</option>...</optgroup>
  <optgroup label="English"><option>BSB</option>...</optgroup>
</select>
```

One choice from a list too long to show: a Bible version, a book, a chapter, a layout. Always the native `<select>`
(44 pixels high, a name from a `<label>` or `aria-label`), with `<optgroup>` when the list has kinds (versions by
language). The closed control shows the current choice, so nothing else needs to say it. Not for several choices at
once (use toggle buttons or checkboxes inside a menu) and not for commands (use buttons).

## Menu that opens in place

```html
<details class="ows-more">
  <summary>More tools<span class="ows-count">9</span></summary>
  ...buttons or links...
</details>
```

A named group of choices that stays closed until asked for: the native `<details>` and `<summary>`. The summary says
what is inside in plain words, with a count (`ows-count`) when that helps. Keep the few things most readers use out in
the open and put the rest behind one menu; one level only, never a menu inside a menu. If a page draws its menus again,
it keeps each one open or closed as the reader left it and puts the keyboard focus back.

## Notes

`<div class="ows-note"><p>...</p></div>` for context a reader may need; `<p class="ows-note-small">` for a line under a
section (when it was last checked, a licence).

## Draft banner

```html
<div class="ows-draft" role="note"><p>A first draft. It is not Scripture. Please tell us what is wrong.</p></div>
```

Only at the top of a dialect draft or a course in another language that its speakers have not reviewed (principle 2).
Say what the text is and how to help; never how it was made, and promise nothing about when.

## Draft line of a language

```html
<div class="ows-langdraft" lang="es"><span class="ows-label ows-label-draft">Borrador</span>
  <span>Esta traducción es un borrador: todavía no la han revisado hablantes del idioma.</span>
  <button type="button" class="ows-langdraft-report">Avisar de una línea</button></div>
```

- The whole site read in a language whose speakers have not yet reviewed its text (`site_parts.DRAFT_LANGS`: Spanish,
  Chinese, French) is a "text in another language" of principle 2, so every page says Draft once: this one line under
  the header, never a banner per section and never a badge on a card. Never write it by hand: the language script adds
  it on every page, tool pages too, and the words come from the language's strings file (`ui.draft`).
- The link opens the Feedback panel with the page, the language code and two prompts already in it ("The line as it
  reads now", "How it should read"). Nothing is sent until the reader presses Send. The panel sends the language code.
- When a language's reviewers have been through the text, take its code out of `DRAFT_LANGS`; the line goes.
- The same wording rule as every label: Draft, and "not yet reviewed by speakers of the language". Never "machine",
  "AI", "automatic", "unverified" or "not checked", in any language (`tests/test_no_ai_labels.py` holds the lists).

## Statement box

```html
<div class="ows-statement">
  <p class="ows-statement-main">We build free software tools that bring people closer to Jesus, starting with Japan.</p>
  <p>One or two plain sentences that say why.</p>
</div>
```

The one sentence a page or the group is for, first on the page, before any button. At most one per page, one main
sentence, and no more than two supporting sentences. It is text, not a link.

## A card with a label

```html
<li class="ows-card"><h3><a href="...">Translation Benchmark</a> <span class="ows-label ows-label-draft">Draft</span></h3>
  <p>One or two sentences.</p>
  <p class="ows-card-src"><a href="...">Source: where the text comes from</a></p></li>
```

When a card needs a label (Draft, Being built) or a second link (a source), the card is not itself a link: the name in
the heading is the link, the label sits beside it as a word, and the rest is text. Use it for a whole list, not for one
card among link cards.

## Feature panel

`<div class="ows-feature">` with a heading, a sentence and one `ows-btn`: one thing shown as an app (the Study Workspace
card on the tool shelf). At most one per page.

## Both languages in the page

`<div class="ows-en">...</div><div class="ows-ja" lang="ja">...</div>`: the language switch shows one. Use only when the
strings file (`frontends/i18n/ja.json`) cannot hold the text, such as a page written first in Japanese. A reader in any
other language of the site is shown the English block, translated from that language's strings file like the rest of
the page: after changing such a block, run `python3 scripts/i18n_tool.py extra` to list the English that the other
strings files now need.

## Learning parts (the learn page)

The parts of a lesson app. They share three rules: a state is a word and a mark, never color alone; every control is a
real button or link, 44 pixels high at least; movement uses `--motion-fast` (150 ms) and `--motion-slow` (300 ms), which
are zero when the reader asks for less motion. No new color: navy `--brand` for action, `--ok` only for "right" and
"checked", `--conflict` only for "not quite".

### State

```html
<span class="ows-state">Draft</span>
<span class="ows-state ows-state-review">In review</span>
<span class="ows-state ows-state-checked">Checked by a person</span>
```

Who has checked a lesson, a phrase or a verse. Three states only, each with its own mark (pencil, dots, check) and its
word. On every exercise, beside the thing it describes. Never a person's name.

### Track

```html
<ul class="ows-tracks">
  <li class="ows-track"><span class="ows-track-num">1</span><h3>Reading</h3><p>One line.</p>
    <p><span class="ows-state ows-state-checked">Checked by a person</span></p>
    <a class="ows-btn ows-btn-main" href="#reading">Open</a></li>
</ul>
```

A way into a course on the app home: number, name, one line, state, one button. Three at most in a row; they stack
under 600 pixels. The numbers recommend an order; they lock nothing.

### Steps

```html
<ol class="ows-steps">
  <li><a class="ows-step is-done" href="#..."><span class="ows-step-mark" aria-hidden="true"></span>
    <span class="ows-step-text"><b>Genesis 1:1</b><span>God made everything.</span></span>
    <span class="ows-step-word">Done</span></a></li>
</ol>
```

The lessons of a unit as rows. A row is one link or one button, 44 pixels high at least. The mark and the word say the
state together: to do (empty ring, no word needed beyond the lesson name), `is-done` (check, "Done"), `is-due`
(turning arrow, "Review due").

### Progress

```html
<p>Step 3 of 12</p>
<div class="ows-progress" aria-hidden="true"><span style="width: 25%"></span></div>
```

How far through a lesson: 8 pixels, `--brand`. Always beside the same fact in words, so the bar itself is hidden from
screen readers. It grows in `--motion-slow`.

### Choice and result

```html
<div class="ows-choices" role="group" aria-label="Answers">
  <button type="button" class="ows-choice" aria-pressed="false"><span>God</span><span class="ows-choice-word">Right</span></button>
</div>
<div class="ows-result is-right" role="status"><p>Right.</p><p>...</p></div>
```

One answer among several, one question a screen. Picked: `aria-pressed="true"` (accent border and tint). After the
check, add `is-right` to the right one and `is-wrong` to a wrong pick: each shows its word (`ows-choice-word`) and a
mark, and the wrong one a dashed border. The result note under the question says "Right." or "Not quite. The answer:"
with the answer; `role="status"` so it is read out. A wrong answer costs nothing.

### Tiles

```html
<div class="ows-tiles ows-tiles-answer" aria-label="Your answer"></div>
<div class="ows-tiles"><button type="button" class="ows-tile">...</button></div>
```

Words or pieces to put in order. Two boxes: the answer (dashed) and the pool. A tile is a button: a tap, Enter or Space
moves it to the other box, and the focus stays on it. No dragging is needed.

### Meter

```html
<div class="ows-meter">
  <div class="ows-meter-cols">
    <div class="ows-meter-col"><h3>Natural</h3><p>How easily it reads today</p>
      <dl><div><dt>Characters a sentence</dt><dd>32.1</dd></div></dl></div>
    <div class="ows-meter-col"><h3>Preserves the original</h3><p>How closely it follows the Greek and Hebrew</p>
      <dl><div><dt>Greek words with a link</dt><dd class="is-none">not measured</dd></div></dl></div>
  </div>
  <p class="ows-meter-foot">Measured by a computer. A draft until people rate it.</p>
</div>
```

Two measures side by side, each a heading, one sentence, and a short list of measured numbers with plain names. Never
one score, never a bar, never the two added together, and never the word "accurate". A number that is missing says
"not measured" (`is-none`). The foot line says who measured it. The columns stack on a phone.

## Footer, feedback button, updates notice (built in)

The build adds the footer (sources and licences, no data collected, updates, the group's name), the feedback button
(bottom right) and the updates notice (top, shown only to a returning visitor when an entry was added since
their last visit, until read; a first visit only remembers the latest entry). They use the `--ows-*` tokens. Do not add another footer.

## Notes for maintainers

- `frontends/home/index.html` (the tool shelf) now relies on the tokens the build injects. Publishing it again as a
  standalone claude.ai artifact would need `design/tokens.css` pasted into its head.
- A new page that needs a helper from the build: the page list in `scripts/build_site.py` (`OTHER_PAGES`) gives it the
  whole chrome; there is nothing to copy.

## Notice a reader can close

```html
<div class="ows-notice ows-draft"><p>Draft: ...</p><button type="button" class="ows-notice-x" aria-label="Close">×</button></div>
<button type="button" class="ows-label ows-label-draft" hidden>Draft</button>
```

- For a warning or a note a reader has read and wants out of the way (a text's note).
- Closed is kept on the device (`localStorage`, wrapped in try/catch) per notice, as a fingerprint of its text: a notice
  whose text changes shows again.
- A closed draft notice is never gone: its `ows-label-draft` chip stays in view, and pressing it opens the notice again.
- The close button is drawn `--ctl` and touches as `--tap`; focus moves to the chip on close and back to the close
  button on reopen.

## Pictures before words (2026-12-07)

The owner of the group asked (2026-12-07) that the site be "a lot more image-based and visual ... less wordy but still have the same amount of good
content". Three parts carry that on the home page; use them before writing a paragraph.

- **Two products** (`ows-duo`): a list of two `ows-card` items, each with its mark (the ring with one letter) at 128
  pixels, its name as the link, one line (`ows-tag`), and the detail inside `ows-more` ("What is inside"). The mark is a
  second way into the same link, hidden from assistive technology so the link is not read twice.
- **Path** (`ows-path`; `ows-steps` is the lesson list of the learning app): an ordered list of at most four steps, each a small one-colour drawing (`ows-pic`, drawn for
  this site, `aria-hidden`), one bold word and a few more words. Use it only when the order is real.
- **Find us** (`ows-social`, built by `site_parts.social`): a list of buttons, each the other site's own mark
  (`aria-hidden`) and its name as text, with an `aria-label` that says whose page opens. The marks are LinkedIn's and
  GitHub's, black on the light theme and white on the dark one, never tinted or altered, and smaller than our own ring.
  GitHub's is drawn inline (`ows-ic`, `--other-mark`). LinkedIn's is LinkedIn's own file from its download page
  (`ows-li`, `frontends/brand/linkedin`, a `<picture>` that swaps InBug-Black for InBug-White in dark mode), 21 pixels
  tall (LinkedIn's minimum on screen) with one [in] width of clear space before its name. A mark is never shown without its name beside it or an accessible name.

Words that explain stay one step away (`ows-more`, or the Read page), never deleted.

## Motion (2026-12-10)

The group's owner asked (2026-12-10) that the site feel dynamic and app-like, with the small motions of an app such as
Duolingo, while it stays a static site. `design/motion.css` holds every motion; a page adds none of its own.

- **Page to page:** the browser's View Transitions cross-fade one page into the next (`@view-transition`), and the header
  bar (`.a2bar`) keeps its place. A browser without them opens the next page as before. In the learning app, moving
  between screens (home, a track, a lesson) cross-fades the same way (`document.startViewTransition`).
- **Into view:** below the first screen, a section, a card or a list row rises once (`ows-rise`, `--motion-slow`) as it
  comes into view (`site_parts.MOTION_JS` adds `.ows-rise-in`). Nothing is hidden before: without the script the page is
  all there, and the first screen never moves.
- **Pressed:** buttons, choices, tiles, lesson rows, link cards and the header controls give a little (`scale(0.97)`)
  while pressed, in `--motion-fast`. The Study Workspace does the same for its rail, switches, chips and tile tabs, and
  a tile it opens rises in (`frontends/workspace/app.css`).
- **Lessons:** each step rises in, a tile rises where it lands, the progress bar grows (`--motion-slow`), the right answer
  grows once and its word rises in; a wrong answer is shown by its dashed border and word, never by a shake.

- **The ring turns (2026-12-14):** the group's owner asked that the wheel logo turn, and the same day that every ring
  turn under a pointer, "all of them everywhere wherever they are". One class does it: `ows-ring` on the element that
  wraps the ring image (`site_parts.brand_mark()` writes it for the header, the footer and the Study Workspace; the
  large marks on the home pages and the marks of the two beta products carry it in their pages). The ring makes one turn
  (`--motion-turn`, 4 seconds) while a pointer is on it or it is pressed, while a link or button that holds it is under
  a pointer or has keyboard focus, while the name beside it in the header (`.brandname`) is under a pointer, and while
  the title link of its card is under a pointer or has keyboard focus; it turns back after. On a touch screen one tap turns it once. Only the home page's large ring also carries
  `ows-ring-open`: one slow turn when the page opens (`ows-turn`), then rest. It never loops, and one turn is under the
  five seconds after which WCAG 2.2.2 asks for a pause control. With less motion asked for, no ring moves at all.
- **A mark with a letter (`ows-ringmark`):** the ring with a G (Gospelingo) or an O (Open Word) is two pictures of the
  same size, one on the other, so that the ring turns and the letter stays upright:
  `<span class="ows-ringmark"><picture class="ows-ring">` the plain ring (`brand/oss-mark-sm.svg` and `-dark`)
  `</picture><picture class="ows-ringmark-letter">` the letter alone (`brand/letter-g.svg`, `letter-o.svg` and
  `-dark`, `alt=""`) `</picture></span>`. The build makes the letter files from `mark-g.svg` and `mark-o.svg`
  (`site_parts.letter_svg`) and stops if a mark is no longer the plain ring plus one letter; never edit them by hand.
  At rest the two layers look the same as the mark file. `mark-g.svg` and `mark-o.svg` stay for the link-preview cards.

Rules: durations only from `--motion-fast`, `--motion-slow` and, for the ring alone, `--motion-turn`, which are 0 when
the reader asks for less motion (and the reveals, cross-fades and the turn do not run at all then); only `transform` and
`opacity` move, so the layout never shifts; nothing loops, nothing bounces, and nothing plays by itself except the one
turn of the ring on the home page; larger text and both languages work the same with or without it.
