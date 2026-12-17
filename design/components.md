# Components

Live examples: `/design/` on the site (source `design/gallery.html`). Styles: `design/components.css`, which the build
puts on every hand-written page, and `design/chrome.css` (the site header and footer), which it puts on every page.
Every class starts with `ows-`. Colors and sizes come only from `design/tokens.css`.

## Site header (every page, built in)

`site_parts.site_bar(home, folder)` builds it and `design/chrome.css` draws it; never copy it by hand.

```html
<nav class="a2bar" aria-label="Site">
  <a class="brandname" href="./"><span class="osslogo">...</span><span>Open Scripture Systems</span></a>
  <div class="a2links"><a href="./#glance">Beta products</a><a href="./tools/" aria-current="page">Tools</a>
    <a href="./projects/">Projects</a><a href="./join/">Join us</a></div>
  <div class="owsctl" data-ows-controls>...</div>
</nav>
```

- The ring and the group's name are the way home. Then the four places of the site, then the controls at the top right.
- The place a reader is in carries `aria-current="page"` (heavier, underlined). A pointer draws the marker stroke under
  a place (`--mark-hit`).
- It sits on the site grid (`--grid-max`, `--gutter`). A tool page sets `--bar-max` and `--bar-gutter` so the bar lines
  up with the tool under it.
- Under 860 pixels the places move to a second row under a hairline, and the name and the controls keep the first.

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
- Each button is a rectangle with a 1 pixel outline (`--r-ctl`), at least 44 pixels square to the touch, with a
  visible 3 pixel focus ring, and states its state with `aria-pressed`.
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

`<body class="ows-page">` and `<div class="wrap">`: paper background, ink text, the site grid (`--grid-max`, 1200
pixels, with `--gutter` at the sides), everything left aligned. Running text keeps to `--measure` (62 characters) inside
the grid. Size carries the hierarchy: `h1` at `--fs-h1`, `.ows-lede` for the opening sentence at `--fs-lede`, each `h2`
at `--fs-h2` under an ink rule, `h3` at `--fs-h3`, text at `--fs-body` (18). `.ows-muted` for secondary text.

## Bands (the home page)

```html
<body class="ows-page ows-bands">
<div class="wrap">
  <section class="ows-band"><div class="ows-in">...</div></section>
  <section class="ows-band ows-band-sheet"><div class="ows-in">...</div></section>
  <section class="ows-band ows-band-deep"><div class="ows-in ows-split ows-split-wide">...</div></section>
  <section class="ows-band ows-band-signal"><div class="ows-in ows-split">...</div></section>
</div>
```

- A page of bands is a stack of full-width bands, each holding one idea. The content of a band sits in `.ows-in`, on
  the site grid. `--band` is the space above and below it.
- Four grounds: paper (`ows-band`), sheet (`ows-band-sheet`), deep (`ows-band-deep`: navy, `--on-deep` text,
  `--deep-muted` paragraphs, the same in both themes) and signal (`ows-band-signal`: amber, `--on-signal` text). One
  signal band a page at most: the way in to join.
- The heading of a band is its `h2`, without the rule a reading page gives it; the paragraph right after it is a lede.
- On the deep band the main button is the signal color and the focus ring is the signal color; on the signal band the
  main button is ink and the focus ring is ink.
- `.ows-split` puts two columns on the grid (a statement and what follows from it, or two lists side by side);
  `.ows-split-wide` makes them 5 to 7. One column under 900 pixels.

## The statement (the home page)

```html
<section class="ows-band ows-hero"><div class="ows-in">
  <h1 class="ows-statement-h">The one sentence that says what the group is.</h1>
  <p class="ows-lede">Two or three short sentences.</p>
  <p class="ows-row"><a class="ows-btn ows-btn-main" href="./join/">Join us</a><a class="ows-go" href="#glance">See what we are building</a></p>
</div></section>
```

The title of the home page is the sentence that says what the group is, at `--fs-statement` (up to 76 pixels), in at
most 21 characters a line. One main button and one marker link under it. Only the home page has it.

## The ring thread (every page of the group)

```css
.ows-page::before   /* drawn by components.css on any .ows-page that has --ring-day */
```

Kentaro, 2026-12-17: "Get rid of the pause ring button. We don't need that ... get rid of the random ring on the bottom,
and just have the big title thing ... put the ring across the website or something, like the entire thing". One word ring,
the same size (`--thread`, 620 to 1500 pixels) and place on every page that carries it, faint behind the top of the page,
where it stays while the page moves. Its top arc meets the statement on the home page and the page's title everywhere
else, so the site reads as one ring from page to page. It is the ring of the page's language
(`frontends/home/rings/ring-<lang>.svg`, made by `scripts/build_rings.py` with the logo's own builder: Greek, Hebrew and
Aramaic in every ring, and the page's word for John 1:1). The build writes `--ring-day` per page with the page's depth
(`scripts/build_site.py`, `ring_style`), for `html:lang()` and `html.owsja`, so a change of language needs no reload and
only one ring downloads; a page without it draws nothing. Apps and lessons (`learn`, `gospel-japanese`, `screen-guide`),
each tool page (Interlinear Reader and the rest), the auth return page and the print cards carry none.

The ring is a CSS mask over one colour (`--brand` on paper, `--ink` on the dark paper), so it is never a page's largest
paint: 0.11 on the home page, 0.07 behind the reading pages' lists and long text. It never moves on its own, so it needs
no pause button: where the browser can tie an animation to the scroll (`animation-timeline: scroll()`) it turns half a
turn over the page's whole length, elsewhere it stands still, and with less motion asked for it stands still. Bands with
their own colour lie over it; the home page's statement band is clear so the ring shows through.

## The wall (the home page)

```html
<section class="ows-wall" aria-labelledby="call" data-ows-wall><div class="ows-wall-stage">
  <div class="ows-wall-stream" aria-hidden="true" translate="no">...the ring's words, falling...</div>
  <div class="ows-wall-bricks" aria-hidden="true" translate="no">...rows of .ows-brick, the word for "language"...</div>
  <div class="ows-in ows-wall-call"><h2 class="ows-call" id="call"><span>First line.</span> ...</h2></div>
</div></section>
```

Kentaro, 2026-12-16: "Jericho wall: where's the wall? The wall animation of breaking as you scroll down, of a bunch of
words" and "The ring goes, and it pours through the wall of language. Language is separating, and it just changes
colors". The stream falls from the ring thread above (the wall has no ring of its own since 2026-12-17); the middle of
every row, where the wall breaks first and all a phone shows, is Japanese and Chinese. `scripts/home_wall.py` writes the
stream and bricks (with the sources of every word) in place of
`__WALL__`; the call is the only text a reader or a screen reader gets, so every other part is `aria-hidden` and
`translate="no"`.

- **One number:** `--p` on `.ows-wall`, 0 to 1, how far its track has scrolled, written by the page with `OWS.onScroll`.
  The stage derives `--dawn` (paper to deep navy, mixed in oklab) and `--c` (the call fading in, only once the navy is
  almost full). Each brick has its side `--s`, `--a` (its distance from the middle), its turn `--r` and fall `--f`,
  baked at build time, so every build and every screenshot is the same. Only transform, opacity and colour move.
- **The track:** 280vh with a sticky stage of one screen, set in CSS under `(scripting: enabled)` and
  `(prefers-reduced-motion: no-preference)`, so the page never grows after it opens.
- **The still moment:** without scripts, or with less motion asked for, the wall is one screen at `--p: 0.56` on the
  full navy with the call: broken open in the middle, nothing moving.
- **The page's own word** in the stream is one span per language; the page shows the one that matches `<html lang>`.

## Horizon (the gallery only since 2026-12-16)

The home page no longer uses it (the ring went behind the statement and the wall took its place); it stays in
`design/gallery.html` and in components.css for a page that wants a call over a rising ring.

```html
<div class="ows-dawn" data-ows-dawn>
  <section class="ows-band ows-hero">...the statement...</section>
  <section class="ows-horizon" aria-labelledby="call">
    <div class="ows-in"><h2 class="ows-call" id="call"><span>First line.</span> <span>Second line.</span> <span>Third line.</span></h2></div>
    <div class="ows-orbit" aria-hidden="true"><div class="ows-orbit-turn">
      <img class="ows-orbit-day" src="./brand/oss-mark.svg" alt=""><img class="ows-orbit-night" src="./brand/oss-mark-dark.svg" alt=""></div></div>
    <button type="button" class="ows-orbit-pause" aria-pressed="false" hidden>Pause the ring</button>
  </section>
</div>
```

The group's owner described it (2026-12-14): the page "changes color from gray to dark blue", there is "a big wheel" of
the ring logo, "just the top half of it is like Earth, slowly rotating", and "really big text".

- **The ground.** The statement and the horizon sit in `.ows-dawn`. As the page scrolls toward the call, the page's
  script sets `--dawn` from 0 to 1 and the paper turns to the deep navy (`.is-live`). The text turns light once the
  ground is dark enough to carry it (`.is-night`), and buttons take the signal color then. Without the script, or with
  less motion asked for, the statement stays on paper and the horizon is the deep band: both readable as they are.
- **The call** (`h2.ows-call`): up to three short lines, each a `<span>`, at 34 to 112 pixels.
- **The ring** (`.ows-orbit`): the ring mark at up to 1500 pixels, with only its top half in view, like a horizon. It
  is decoration (`aria-hidden`); the day and night drawings cross-fade with the ground.
- **It turns** once in `--motion-orbit` (four minutes). It moves for longer than five seconds, so it has a pause button
  beside it (WCAG 2.2.2): a real button with `aria-pressed`, shown by the script, that sets `.is-paused`. The script
  also stops it while it is off screen (`.is-away`). With less motion asked for it does not turn at all and the button
  stays hidden.
- One horizon on the site: the home page.

## Buttons

```html
<a class="ows-btn ows-btn-main" href="...">Join us</a>
<a class="ows-btn" href="...">Open the study tools</a>
```

- A button is a rectangle (`--r-ctl`): the main one filled with the group's navy, any other an ink outline that fills
  with ink under a pointer.
- One `ows-btn-main` per section at most: the one action of that section. A link that goes somewhere is an `<a>`; an
  action on the page is a `<button>`.
- A button says what happens ("Open Gospelingo", "Go to the form"). No arrow after the words, no "Label: explanation".
- Disabled: the `disabled` attribute (or `aria-disabled="true"` on a link), and say why nearby.
- Group buttons in `<div class="ows-row">`.
- Size: a button is drawn `--ctl` high (44, and 36 on phones up to 600 pixels) with `--ctl-pad` at its sides; its touch
  area is always at least `--tap` (44 by 44). `ows-btn` and `ows-chip` carry the invisible edge that makes up the
  difference; any other control drawn smaller than `--tap` adds the class `ows-hit`. Fields and selects stay `--tap` high,
  because a native control cannot take the edge.

## Marker link

```html
<a class="ows-go" href="./read/">Read the whole story</a>
```

A way on to another place of the site, set as text: semibold, underlined. A pointer or the keyboard draws a marker
stroke behind it (`--mark-hit`), the same mark a reader puts on a word in the study tools. The names in ruled rows, the
names of products and the places in the header take the same stroke. Use it beside the one main button of a section
instead of a second button.

## Ruled rows (lists of things to open)

```html
<ul class="ows-cards">
  <li><a class="ows-card" href="..."><b>Word Study</b><span>What it helps you do.</span></a></li>
</ul>
```

- A list of things to open is ruled rows, not boxes: an ink rule above the list, a hairline under each row, the name
  large on the left and one sentence about it on the right (5 to 7). On phones the two stack.
- The whole row is the link; the marker stroke grows behind its name.
- The class names keep the word "card" from the older design; nothing here is a bordered card.

A row that says more than one line (a role, a way to help) is not a link. Add `ows-cards-split`: the heading on the
left, its paragraphs on the right. `<p class="ows-need">` is the line that says what a person needs for it.

```html
<ul class="ows-cards ows-cards-split">
  <li class="ows-card"><h3>If you read Japanese</h3>
    <p>What the work is.</p>
    <p class="ows-need">You do not need Greek.</p></li>
</ul>
```

## Index

```html
<ul class="ows-index">
  <li><a href="./tools/#word"><b>Study a word</b><span>Word Study, Hebrew Word Study, Word Wheel</span></a></li>
</ul>
```

Ruled rows in a narrow column: a name and what is under it, one above the other. For the groups of tools, the kinds of
projects and the ways to help on the home page, two lists side by side in `.ows-split`. On the deep and signal bands
the rules take the band's ink.

## Two doors

```html
<h2 id="paths">Two ways to join</h2>
<div class="ows-split">
  <section class="ows-track" aria-labelledby="door-a"><h3 id="door-a">Between jobs</h3>
    <p>Who it is for.</p> <p>What it asks.</p>
    <dl class="ows-defs"><dt>Designer</dt><dd>8 weeks, at 5 hours a week</dd></dl>
    <a class="ows-btn" href="./apply/?path=between-jobs">Apply between jobs</a></section>
  <section class="ows-track" aria-labelledby="door-b"><h3 id="door-b">Volunteer internship</h3> ... </section>
</div>
```

Two ways into the same thing, for two kinds of people (the Join page): two tracks (Learning parts, Track) in one split,
side by side and the same height, one above the other under 900 pixels. Each has a name, a few one-line paragraphs and
one button that says where it goes; neither button is the main one. Two only: three or more things are ruled rows.
A door may also hold a short list of plain lines (`ul`, what the door is and is not) and short answers
(`dl.ows-defs`, a name and what goes with it, such as each role and its minimum time). Inside a door both take the
door's small type, and the short answers have tight rows: side by side on a wide screen, one above the other on a phone.

## Columns

```html
<ul class="ows-cols">
  <li><h3>Together, online</h3><p>One paragraph.</p></li>
  <li><h3>In the open</h3><p>One paragraph.</p></li>
</ul>
```

A few things that are true at once (how the group works): three columns, each a short heading over one paragraph,
under an ink rule. They are not steps and carry no numbers, because there is no order. One column under 800 pixels.

## Short answers

```html
<dl class="ows-defs">
  <dt>Who can join</dt><dd>One or two sentences.</dd>
</dl>
```

A question on the left and its answer on the right, a hairline between rows (the 30-second summary of Join us). One
column on phones.

## Panel

```html
<div class="ows-panel"><p>Fill in a short form.</p> ...the one main button... </div>
```

The one block of a page a reader acts in (the form of Join us): a sheet with the signal color as a rule above it. At
most one a page.

## Product

```html
<ul class="ows-products">
  <li class="ows-product">
    <a class="ows-shot" href="./learn/" tabindex="-1" aria-hidden="true"><img src="./shots/gospelingo-en.webp" width="1440" height="900" alt="" loading="lazy"></a>
    <div><h3><a href="./learn/">Gospelingo</a> <span class="ows-label ows-label-beta">Beta</span></h3>
      <p class="ows-tag">One line.</p>
      <p>Who it is for and what is in it today.</p>
      <p class="ows-row"><a class="ows-btn" href="./learn/">Open Gospelingo</a></p></div></li>
</ul>
```

- A product is shown by a real picture of its own screen (`ows-shot`), taken from the built site, in each language of
  the page (`ows-en`, `ows-ja`), with `width` and `height` so nothing shifts as it loads. Never a drawing or a mock-up.
- The picture is a second way into the same link as the name, so it is hidden from assistive technology and from the
  tab order.
- The name at `--fs-h2` with its label as a word, one line (`ows-tag`), a short paragraph, one button.
- The second product is mirrored on wide screens; under 900 pixels the picture comes first for both.

## Interlinear (one verse to try)

```html
<div class="ows-il" data-ows-il>
  <p class="ows-il-ref">John 1:1</p>
  <ol class="ows-il-words" translate="no">
    <li><button type="button" class="ows-il-w" aria-pressed="false" style="--i:0" data-ows-key="G1722" data-p="Preposition">
      <span class="g" lang="grc">Ἐν</span><span class="t">En</span><span class="e">In</span></button></li>
  </ol>
  <div class="ows-il-out" role="status" aria-live="polite"><p>Press a Greek word.</p></div>
  <p class="ows-il-src">Where the text comes from, and a way to the whole chapter.</p>
</div>
```

- The live example of the home page, on the deep band: one verse in Greek, each word a button with its reading and the
  English under it. `site_parts.home_interlinear()` builds the words from the Interlinear Reader's own data.
- Pressing a word marks it with the signal color and `aria-pressed="true"`, marks the other places of the same word in
  the verse with an underline (`.is-same`), and says what it is in `ows-il-out`, with a link to its word study.
  `role="status"` reads the answer out. Color is never the only sign.
- Every word is at least 44 pixels to the touch, and the keyboard reaches each one.
- Always a source line (`ows-il-src`): the texts and their licence. Only texts the sources page lists.
- Languages: only the list of words carries `translate="no"` (the Greek, and the English under it, stay as they are).
  The reference, the answer and the source line are written in English and Japanese and translated for every other
  language by the language script: the grammar terms through the class `parse`, the sentences through the strings
  file (`text`, `blocks`, `patterns`). A new sentence in the page's script needs its entry in every strings file.
- The words arrive one after another as the verse comes into view (`--i`); with less motion they are just there.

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

## Form

```html
<form class="ows-form" novalidate>
  <div class="ows-field"><label for="ap-name">Full name</label>
    <input class="ows-input" id="ap-name" name="name" type="text" autocomplete="name" required></div>
  <div class="ows-field"><label for="ap-work">Links to your work (optional)</label>
    <p class="ows-hint" id="ap-work-hint">One link on each line. We do not take files.</p>
    <textarea class="ows-input" id="ap-work" name="work_links" aria-describedby="ap-work-hint"></textarea></div>
  <fieldset class="ows-field">
    <legend>Do you agree with this statement of faith?</legend>
    <div class="ows-checks">
      <label class="ows-check"><input type="radio" name="faith" value="yes" required> Yes</label>
      <label class="ows-check"><input type="radio" name="faith" value="no" required> No</label>
    </div>
  </fieldset>
</form>
```

A page of questions a person answers and sends (the volunteer application, `/join/apply/`). Not for one search box (use
the filter of the interaction kit) and not for a choice that acts at once (use a select or buttons).

- A question is `ows-field`: a `<div>` with a `<label for>` and its control, or a `<fieldset>` with a `<legend>` and a
  group of choices. A hint is `<p class="ows-hint">` between the label and the control, tied to it with
  `aria-describedby`.
- `ows-input` is a text field or a text box: as wide as the measure, `--tap` high, 16 pixel text so a phone does not
  zoom in. One choice from a long list is `ows-select`. Choices to tick are `ows-check` rows inside `ows-checks`: the
  whole row is the label, so it is the touch target, and the native box is 24 pixels.
- Every question needs an answer unless its label ends with "(optional)". Say that once at the top of the page; do not
  mark each required one with a star.
- A question left wrong gets `aria-invalid="true"` on its control and one `<p class="ows-error">` under it that says
  what to do in words. The color of the border is never the only sign. Move the focus to the first one.
- The button that sends is the one `ows-btn-main` of the page, in the `ows-panel` at the end, with the line that says
  where the answers go. While nothing can be sent it is `disabled`, and a sentence beside it says why.
- Use no placeholder text as a label, and take no files: ask for a link.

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

The one sentence a reading page is for, first on the page, before any button, set beside an ink rule on its left. At
most one per page, one main sentence, and no more than two supporting sentences. It is text, not a link. (The home page
says its sentence as its title instead: The statement, above.)

## A row with a label

```html
<li class="ows-card"><h3><a href="...">Translation Benchmark</a> <span class="ows-label ows-label-draft">Draft</span></h3>
  <p>One or two sentences.</p>
  <p class="ows-card-src"><a href="...">Source: where the text comes from</a></p></li>
```

When a row needs a label (Draft, Being built) or a second link (a source), the row is not itself a link: the name in
the heading is the link, the label sits beside it as a word, and the rest is text. Use it for a whole list, not for one
row among link rows.

## Feature panel

`<div class="ows-feature">` with a heading, a sentence and one `ows-btn`: one thing shown as an app (the Study Workspace
on the tool shelf), on the deep navy in both themes. At most one per page.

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

## Site footer, feedback button, updates notice (built in)

`site_parts.site_foot(home, by)` builds the footer and `design/chrome.css` draws it, under an ink rule, on the site grid:

- on the left, who signs the page (the ring and the name), one line that the group is volunteers and not a company, and
  Find us (`ows-social`);
- on the right, three short lists of places: What we make, The group, In the open;
- below, in small text, the credit to the open sources, that we are open to correction, and that the site collects no
  data.

One column under 800 pixels. Do not add another footer. The build also adds the feedback button (bottom right) and the
updates notice (top, shown only to a returning visitor when an entry was added since their last visit, until read; a
first visit only remembers the latest entry). They use the `--ows-*` tokens and the same small corners.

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

## Pictures before words (2026-12-07, redrawn 2026-12-14)

The owner of the group asked (2026-12-07) that the site be "a lot more image-based and visual ... less wordy but still have the same amount of good
content". Since the 2026-12-14 redesign these parts carry that on the home page; use them before writing a paragraph.

- **Product** (`ows-products`, above): each of the two beta products with a real picture of its screen.
- **One verse to try** (`ows-il`, above): the tools shown by using them, not by describing them.
- **Find us** (`ows-social`, built by `site_parts.social`): a list of buttons, each the other site's own mark
  (`aria-hidden`) and its name as text, with an `aria-label` that says whose page opens. The marks are LinkedIn's and
  GitHub's, black on the light theme and white on the dark one, never tinted or altered, and smaller than our own ring.
  GitHub's is drawn inline (`ows-ic`, `--other-mark`). LinkedIn's is LinkedIn's own file from its download page
  (`ows-li`, `frontends/brand/linkedin`, a `<picture>` that swaps InBug-Black for InBug-White in dark mode), 21 pixels
  tall (LinkedIn's minimum on screen) with one [in] width of clear space before its name. A mark is never shown without its name beside it or an accessible name.

The two-product list with letter marks (`ows-duo`), the path of small drawings (`ows-path`, `ows-pic`) and the icon
tiles of the older home page are gone; do not bring them back. Words that explain stay one step away (`ows-more`, or
the Read page), never deleted.

## Interaction kit (2026-12-15)

The group's owner asked (2026-12-15) that every page be "really cool and interactive, actually have some real stuff
happening", like the home page. The parts of the home page that answer the reader are now one shared script,
`design/kit.js`, put inline on every built page (`site_parts.KIT_JS`). A page turns a part on with a data attribute and
writes no script for it; a page writes script only for what is its own (what a picked word means, say). Shown on
/design/ ("Interaction kit").

The rules of the kit: the page is whole without the script; with less motion asked for nothing moves; only transform and
opacity animate; labels are written in the page, never in the script, so the language layer translates them. Built on
the platform and a published pattern, with no library: IntersectionObserver, requestAnimationFrame and the WAI-ARIA
Authoring Practices tabs pattern.

- **Rise:** `data-ows-rise` on a block makes it rise once as it comes into view, below the first screen only. Use it for
  the few main parts of a page, not for every row: motion everywhere reads as decoration.
- **Progress:** `data-ows-progress` on an element sets `--ows-progress`, from 0 as its top enters the bottom of the
  screen to 1 as it reaches the top third. Style a bar, a fill or a colour mix from it. With less motion asked for it is 1.
- **Loop with pause:** a motion that runs longer than five seconds carries `data-ows-loop` and has a pause button
  (WCAG 2.2.2): `<button type="button" data-ows-pause="#loop-id" aria-pressed="false" hidden><span class="ows-on">Pause
  ...</span><span class="ows-off">Play ...</span></button>`. The button shows only where the loop can move; the loop
  stops while the button is pressed (`.is-paused`) and while it is off screen (`.is-away`). The home page's horizon ring
  is one.
- **Pick and explain:** `data-ows-pick` on a group of `<button data-ows-key="...">` items and one `[data-ows-out]`
  region. Pressing an item marks it (`aria-pressed`), marks the items with the same key (`.is-same`), makes the region a
  polite live region, and fires `ows-pick` on the group with `{item, key, count, out}` for the page to write the
  explanation. The verse to try on the home page is one.
- **Tabs:** `data-ows-tabs` on a wrapper holding a `role="tablist"` of `role="tab"` buttons (each with `aria-controls`)
  and its `role="tabpanel"` panels. One panel shows; arrows, Home and End move between tabs; an address ending in a
  panel's `#id` opens it. Without the script every panel shows, one after another.
- **Filter:** `<input type="search" data-ows-filter="#list-id">` hides the list's children whose text lacks a typed word;
  a `[data-ows-count]` in the same `label` or `form` (or `[data-ows-filter-box]`) shows how many are left.
- **Rise for parts added later:** a part marked `data-ows-rise` that a page adds after it opens rises too; `OWS.rise(el)`
  does the same for a part without the mark.
- **Filter by other spellings:** a list child's `data-ows-text` is matched as well as its text (a name without accents).
- **Swap:** `OWS.swap(fn)` runs `fn` (a change of state in a tool: a new word, chapter or order) inside the browser's
  View Transition, so the old state cross-fades into the new; without them, or with less motion asked for, it just runs.
- **Verse peek:** inside a `data-ows-peek` part, a link to a verse of the Interlinear Reader (`reader/#Book.C.V`) shows
  that verse word by word in a card (`.ows-peek`) from the Reader's own data: after a short wait under a mouse, on
  keyboard focus, on a first tap (a second tap follows the link); Escape, scrolling or a press outside closes it. On a
  narrow screen the card is a sheet at the bottom. `OWS.peekMark = 'G3056'` marks that word in it.
- **Tool head:** `.ows-tool-head` is a tool's name (`h1`), a `.kicker` over it, a `.lede` under it and the tool's main
  controls, on the deep navy like the verse to try. Tokens only.
- **Script helpers:** `OWS.lang()` gives the page's language (en, ja, es, zh, fr), `OWS.calm` is true when less motion is
  asked for, and `OWS.onScroll(fn)` runs `fn` once a frame while the page scrolls or resizes. The kit's script comes after the page's content, so a page
  script that uses `OWS` runs on `DOMContentLoaded`; an `ows-pick` listener can be added at any time.

The page sessions that build pages ask the owner of `design/` for a change to the kit instead of editing it.

## Motion (2026-12-10)

The group's owner asked (2026-12-10) that the site feel dynamic and app-like, with the small motions of an app such as
Duolingo, while it stays a static site. `design/motion.css` holds every motion; a page adds none of its own.

- **Page to page:** the browser's View Transitions cross-fade one page into the next (`@view-transition`), and the header
  bar (`.a2bar`) keeps its place. A browser without them opens the next page as before. In the learning app, moving
  between screens (home, a track, a lesson) cross-fades the same way (`document.startViewTransition`).
- **Into view:** below the first screen, a section, a row or a list item rises once (`ows-rise`, `--motion-slow`) as it
  comes into view (`design/kit.js` adds `.ows-rise-in`). The larger parts of a band (a product with its picture,
  a column) come a little further and slower (`ows-lift`, `--motion-reveal`), and the words of the verse to try arrive
  one after another. Nothing is hidden before: without the script the page is all there, and the first screen never moves.
- **The marker:** the stroke behind a marker link, the name of a row or a product, or a place in the header grows from
  the left under a pointer or the keyboard (`--motion-fast`). Only the background's size moves.
- **Pressed:** buttons, choices, tiles, lesson rows, link rows and the header controls give a little (`scale(0.97)`)
  while pressed, in `--motion-fast`. The Study Workspace does the same for its rail, switches, chips and tile tabs, and
  a tile it opens rises in (`frontends/workspace/app.css`).
- **Lessons:** each step rises in, a tile rises where it lands, the progress bar grows (`--motion-slow`), the right answer
  grows once and its word rises in; a wrong answer is shown by its dashed border and word, never by a shake.

- **The ring turns (2026-12-14):** the group's owner asked that the wheel logo turn, and the same day that every ring
  turn under a pointer, "all of them everywhere wherever they are". On the home page the large ring is the horizon
  (Horizon, above): it turns once in `--motion-orbit` (four minutes) for as long as it is on screen, with a pause
  button beside it because it moves for longer than five seconds (WCAG 2.2.2). Every other ring carries one class:
  `ows-ring` on the element that wraps the ring image (`site_parts.brand_mark()` writes it for the header, the footer
  and the Study Workspace; the Open Word page's large mark carries it in its page). Such a ring makes one turn
  (`--motion-turn`, 4 seconds) while a pointer is on it or it is pressed, while a link or button that holds it is under
  a pointer or has keyboard focus, while the name beside it in the header (`.brandname`) is under a pointer, and while
  the title link of its card is under a pointer or has keyboard focus; it turns back after. On a touch screen one tap
  turns it once. `ows-ring-open` adds one slow turn when a page opens (`ows-turn`), then rest; no page uses it now
  that the home page has the horizon. With less motion asked for, no ring moves at all.
- **A mark with a letter (`ows-ringmark`):** the ring with a G (Gospelingo) or an O (Open Word) is two pictures of the
  same size, one on the other, so that the ring turns and the letter stays upright:
  `<span class="ows-ringmark"><picture class="ows-ring">` the plain ring (`brand/oss-mark-sm.svg` and `-dark`)
  `</picture><picture class="ows-ringmark-letter">` the letter alone (`brand/letter-g.svg`, `letter-o.svg` and
  `-dark`, `alt=""`) `</picture></span>`. The build makes the letter files from `mark-g.svg` and `mark-o.svg`
  (`site_parts.letter_svg`) and stops if a mark is no longer the plain ring plus one letter; never edit them by hand.
  At rest the two layers look the same as the mark file. `mark-g.svg` and `mark-o.svg` stay for the link-preview cards.

Rules: durations only from the motion tokens (`--motion-fast`, `--motion-slow`, `--motion-reveal`, and for the ring
`--motion-turn` and `--motion-orbit`), which are 0 when the reader asks for less motion (and the reveals, cross-fades
and turns do not run at all then); only `transform`, `opacity` and the size of the marker's background move, so the
layout never shifts; nothing bounces; the one thing that plays by itself and loops is the horizon ring, which can be
paused and stops off screen; larger text and both languages work the same with or without it.
