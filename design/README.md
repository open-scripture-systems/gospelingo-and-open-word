# Open Scripture Systems design system

Every page of https://open-scripture-systems.github.io/ follows this folder. Use what is here; do not invent new colors,
fonts, sizes or controls. If something is missing, add it here first (token, component, gallery example), then use it.

| File | What it is |
|---|---|
| `tokens.css` | The one source of truth: every color (light and dark), font, type size, space, radius, focus ring and touch size. |
| `tiers/landing.css`, `tiers/product.css`, `tiers/tool.css`, `tiers/project.css` | The four branches of the tree (below): each redefines the root's type sizes, control sizes and density for one kind of page. |
| `chrome.css` | The site header and the site footer, the same on every page. The build puts it on every page after the tokens. |
| `components.css` | Shared classes (`ows-` prefix) for hand-written pages and the Study Workspace: buttons, ruled rows, bands, the statement and the horizon of the home page, products, indexes, columns, the verse to try, verse blocks, word chips, labels, tables, select, menu, notes, draft banner, feature panel, the learning parts. |
| `motion.css` | How things move: page changes, parts that rise into view, the marker stroke, pressed controls, the horizon ring, lesson steps and answers. Durations only from the tokens. |
| `kit.js` | The interaction kit, inline on every page: parts a page turns on with a data attribute (rise, progress, a loop with its pause button, pick and explain, tabs, filter). See components.md, "Interaction kit". |
| `components.md` | Each component: when to use it, its markup, its accessibility rules. |
| `gallery.html` | Live examples of everything. Published at `/design/` with the real header and footer. |
| `color-baseline.json` | Colors outside the tokens still left in older tool files. The numbers may only go down. |

## The tree (2026-12-15)

The group's owner, 2026-12-15, on the Study Workspace with larger text on: "the font is unusably big. it's good to have
big text for landing page but ... There's got to be a separation between landing page, product page, tool page, and
project page ... They should all kind of have their own design system that's unified, but with an overall design
system. There needs to be a hierarchical design system and a tree structure."

So the design system is a tree with one root and four branches. The root holds everything that must be the same on
every page; a branch changes only how big and how dense things are for its kind of page. A branch never adds a color,
a font or a component of its own: it redefines the root's token names (`--fs-*`, `--ctl`, `--tap`, `--measure`,
`--ows-big-zoom`) under a class on `<html>`. This is the pattern of IBM Carbon's themes (one set of token names, a
theme class that swaps the values: https://carbondesignsystem.com/elements/themes/overview/) and of GitHub Primer's
modes (base and functional tokens, a mode chosen on the root element: https://primer.style/foundations/primitives),
applied to type and density instead of color; density as its own axis follows Material Design's density scale
(https://m3.material.io/foundations/layout/understanding-layout/density).

```
tokens.css (root: color light and dark, fonts, spacing, radius, motion, the type scale, focus, touch size,
|           and with chrome.css, components.css, motion.css and kit.js: the header, the globe language
|           menu, the larger-text control, the footer, the components and the interaction kit)
|
+-- tiers/landing.css   landing   the front door: big display type, the story in bands, the horizon's motion
|                                 home, Tools, Projects, Join
+-- tiers/product.css   product   the beta products: app chrome, 16 px type, 40 px controls, a 28 px title
|                                 Study Workspace (Open Word), the Open Word page (workshop), Gospelingo (learn,
|                                 learn/check), Gospel in Japanese lessons (gospel-japanese)
+-- tiers/tool.css      tool      working screens: 15 px body, 34 px controls with a mouse, dense panes, a 24 px title;
|                                 the page starts with the tool (a title row, one line of help, the controls), no hero
|                                 Word Study, Hebrew Word Study, Passage Companion, Passage Workbench, Grammar Lens,
|                                 Compare, Interlinear Reader, Finder, Factbook, Word Wheel, Screen Guide, the
|                                 Freedom Bible review pages (jpnm-review, review-send)
+-- tiers/project.css   project   reading pages: 16 px body, a 68 character line, a 36 px title, headings that guide
                                  Why, the story (read), Lab and its pages, Languages and its dialect pages,
                                  Lessons, Revival, Sources, Updates, this design system (design), the tract card
```

How it is applied: `site_parts.TIERS` maps every folder to its tier (the same list as above), and the build
(`site_parts.apply_tiers`) writes `class="ows-tier-<tier>"` on `<html>` and puts the tier's file inline on every built
page, in every language. A new page gets a tier in `site_parts.TIERS` in the same change; `tests/test_tiers.py` fails a
page with none or two.

The size gate (`scripts/check_sizes.py`, run by `tests/test_page_sizes.py` in `make check`) opens every page that is not
a landing page in headless Chromium at 1280 and 390 pixels, in English and Japanese, with larger text off, and fails
when running text is over 16 px (Greek and Hebrew over 18 px), an h1 is over its tier's title size or a one-line
control is taller than its tier's controls. The group's owner, 2026-12-15, on a tool page that opened like a landing
page: "Bro, text is way too big. What is going on here? It's way too confusing." Run it on a page before sending it:
`python3 scripts/check_sizes.py --only word-study`.

Larger text is the reader's choice, kept on this device for the whole site. It grows a landing or project page by a
quarter and a tool or product by 15 percent (`--ows-big-zoom`), so a tool's panes still fit. No page opens in larger
text unless the reader chose it.

## What real tools measure (2026-12-15)

Measured in headless Chromium on 2026-12-15 (computed sizes of the first header, its first link, the first h1, the
median paragraph over 40 characters and the median one-line control), at 1280 and 790 pixels. Logos web and the Linear
app need a sign-in, so Biblia (Faithlife's public web reader, the makers of Logos) and Linear's docs stand in for them.
A dash is a size the page did not expose (STEPBible draws its reader in one app frame; YouVersion's and Linear's
"header" is a full-height sidebar).

| Tool | Header 1280 / 790 | Links | Title (h1) | Body | Controls |
|---|---|---|---|---|---|
| GitHub (repository page) | 68 / 52 | 14 | 32 | 16 | 30 / 32 |
| Biblia (Faithlife) | 53 / 53 | 18 | 28 | 19 (the Bible text) | 38 |
| Blue Letter Bible | 31 / 153 (menus open in rows) | 11 to 13 | 14 | 12 to 13 | 23 / 35 |
| YouVersion web | sidebar / 72 | 13 | 39 | 14 | 56 (round icon buttons) |
| Linear docs | sidebar | 16 | 40 | 14 | 32 |
| STEPBible | none | none | none | none | 26 |
| This site's Reader on staging before this change | 58 / 93 (two rows) | 17 | 32 / 24 | 14 | 40 |

What the tree takes from it: a working header of about 52 pixels with 14 pixel links and 32 pixel buttons (GitHub); a
tool's title at 20 to 24 pixels and its body at 15 to 16 (between GitHub and Linear; the Bible text itself may read
larger, as Biblia's does); controls of 32 to 36 pixels (GitHub, Linear); a landing page keeps its display type.

## Principles

1. **The reader first, in every language of the site.** Every page works in English and Japanese, and in larger text,
   from the same two controls in the same place, the top right corner: the globe language menu and larger text.
   Spanish, Chinese and French use the same menu and the same pages (see "Languages" below).
2. **Say what a text is, not how it was made.** Bible text, words a translation added and places where sources disagree are
   labelled with a word, never by color alone. Pages do not say whether a computer or AI helped make something: no
   "machine-made", "AI", "not checked" or "unverified" notes, banners, badges or tooltips (the group's owner, 2026-12-10: "it just
   makes it look bad"). The one status label is Draft, and only on a whole course or text in another language or a
   dialect that its speakers have not yet reviewed (the dialect drafts; the Urdu, Spanish and Chinese courses; the
   site's own text in Spanish, Chinese and French), in the course picker or on that text (for the site's text: one
   line under the header, components.md, "Draft line of a language"), never on a project card. Credits and licence lines stay as each licence asks. Never
   say "reviewed" or "human translated" where it is not true: say nothing instead. `tests/test_no_ai_labels.py` checks.
3. **Plain and confident.** Paper and ink, the group's navy, and one signal color (amber) used rarely. Size carries the
   hierarchy: large headings, 18 pixel text on group pages, lines no longer than about 62 characters, text never smaller
   than 14 pixels. Shapes are rectangles with small corners; lists are ruled rows, not boxes; one main button a section.
4. **Nothing invented per page.** A page uses tokens and components. A new need becomes a new token or component here.
5. **Accessible by default.** WCAG AA contrast in both themes, every control reachable by keyboard with a visible focus
   ring, a name for screen readers, touch targets of 44 pixels, and no sideways scrolling from 320 to 2560 pixels wide.

## When to use what

- **A page many people will use** (a guide, a project page, a form page) is a page on the site, built by
  `scripts/build_site.py`, never a claude.ai artifact. Artifacts are for a few people only.
- **A page of bands** (the home page): `<body class="ows-page ows-bands">`; inside `<div class="wrap">` each idea is a
  full-width `<section class="ows-band">` with its content in `<div class="ows-in">` (components.md, Bands).
- **A reading page** (like Join us, Tools, Projects, the Lab, sources): `<body class="ows-page">`, content in
  `<div class="wrap">` on the site grid, components from `components.css`. Add it to the page list in `build_site.py` (`OTHER_PAGES` for a file anywhere in the
  repo, or the group/Lab list for `frontends/home/`); the build adds the head, tokens, header with the controls, footer,
  feedback button and the `/ja/` path. Add its path to `links.json` under `not_live_yet` until it is released.
- **A tool page** (an interactive tool with data): built from `frontends/<tool>/template.html`. It gets the tokens and the
  header automatically. Use `var(--name)` for any new color; the lint holds the old literal colors at their count.
- **Japanese:** write the page in English and put each Japanese string in `frontends/i18n/ja.json` (the language
  script swaps them). A page written first in Japanese, or text the strings file cannot hold, puts both languages in the
  page: `<div class="ows-en">...</div><div class="ows-ja" lang="ja">...</div>`; the switch shows one.
- **Languages:** the site's languages are `site_parts.ALL_LANGS` (English, 日本語, Español, 中文, Français). A language
  is on the site when its strings file `frontends/i18n/<code>.json` is there: the same sections and keys as `ja.json`,
  plus `meta` (page names, titles and descriptions for link previews and search), `format` (its punctuation for
  references and lists) and `ui` (header, Feedback panel, updates notice, Draft line).
  `python3 scripts/i18n_tool.py template` prints the English of those three sections, `check FILE` says what a file
  still lacks, `links` adds the `/<code>/` paths to `links.json`. The language script sets `lang` and the class
  `ows-lang-<code>` on `<html>` (`owsja` too for Japanese); style a language only through those, and only with tokens.
  Never write a language's name or a `ja`/`en` choice into a page script: read the class.
- **Color:** only `var(--token)`. Meaning colors: `--scripture`, `--added`, `--conflict`, `--draft-*`. Main buttons: `--brand`.
- **Color:** only `var(--token)`. Grounds and the text that goes on them: `--paper` and `--sheet` carry `--ink` and
  `--ink-2`; `--brand` (the group's navy, main buttons) carries `--on-brand`; `--deep` (the deep band, the same in both
  themes) carries `--on-deep` and, for secondary text, `--deep-muted`, with `--deep-rule` for its lines; `--signal`
  (amber, the one accent) carries `--on-signal`. The signal color is one band a page at most, the main button on the
  deep band and the mark under the word picked there; it is never text on paper. Links in running text: `--accent`.
  Meaning colors: `--scripture`, `--added`, `--conflict`, `--draft-*`.
  Study marks (the verse in view, the word picked, differences, note highlights): `--mark-*`, `--hl-*`, `--accent-soft`;
  checked by a person: `--ok`; the border of an input, select or button: `--field-line`.
- **Many choices:** show the current one and keep the rest one step away: `ows-select` for one choice from a list,
  `ows-more` for a named group that opens in place (see `components.md`). Search first, then one level of menus.
- **Type:** `--body` for text, `--display` for headings, `--font-ui` for controls and labels, `--greek`, `--hebrew`, `--urdu` (Urdu Bible text, right to left; `--urdu-naskh` is its flatter "clearer letters" face),
  `--ja-serif` (Japanese Bible text), `--ja-sans` (Japanese interface), `--zh-sans` (Chinese interface, Simplified),
  `--mono` (Strong's numbers, codes).
  Sizes for tools and controls: `--fs-sm` 14 (the floor), `--fs-base` 16, `--fs-md` 18, `--fs-lg` 22, `--fs-xl` 28,
  `--fs-display` 30 to 46. Sizes for group and reading pages (`.ows-page`), where size carries the hierarchy:
  `--fs-body` 18, `--fs-lede` 20 to 24, `--fs-h3` 20 to 24, `--fs-h2` 28 to 44, `--fs-h1` 36 to 60, and `--fs-statement`
  32 to 76 for the one statement of the home page. Large headings use `--lh-display` (1.04) and `--track-display`.
- **Space:** `--sp-1` to `--sp-10` (4, 8, 12, 16, 24, 32, 40, 56, 80, 120); `--band` (56 to 128) above and below the
  content of a band.
- **Grid:** the header, every band, every group page and the footer line up on `--grid-max` (1200) with `--gutter` and
  `--gutter-r` at the sides (16 to 48 pixels, never less than the safe area of a phone). Running text inside it keeps
  to `--measure` (62 characters). `--page-max` 1180 is for tool pages; `--col-max` 760 is a column of text inside the grid.
- **Controls:** `--ctl` (drawn height of a button), `--ctl-pad` (its side padding), `--gap-ctl` (space between controls
  and between the rows of a bar): 44, 14 and 8, and on phones up to 600 pixels 36, 8 and 4, so bars take less of a small
  screen. The touch area never shrinks: `--tap` (44) through `.ows-hit` (components.md, Buttons).
- **Motion:** only `--motion-fast` (150 ms), `--motion-slow` (300 ms), `--motion-reveal` (500 ms, a large part of a
  band arriving), `--motion-turn` (4 s, one turn of a ring mark) and `--motion-orbit` (240 s, one turn of the
  horizon ring on the home page), all 0 when the reader asks for less motion, and only the parts in `motion.css`
  (components.md, Motion). Nothing bounces or hides content. One thing loops: the horizon ring, which has a pause
  button beside it, stops while it is off screen and does not turn at all with less motion asked for.
  Every other ring mark turns once under a pointer or on keyboard focus of its link: put `ows-ring` on the element
  around the ring image and nothing else; a mark with a letter is `ows-ringmark`, so its letter stays upright
  (components.md, Motion).
- **Shape:** rectangles with small corners. `--r-ctl` 4 for every button, field, label, chip and menu; `--r-sm` 3;
  `--r-md` and `--r-lg` 6 for a picture or a panel; `--r-xl` 8 for tool panels; `--r-round` only for what is a circle
  (a step mark, a progress bar). `--r-pill` keeps its name for the tools and the Study Workspace and now equals
  `--r-ctl`: nothing on the site is a pill. Lists are ruled rows (a heavy rule above, a hairline under each row), not
  bordered boxes.

## The site header and footer

`design/chrome.css` draws both; `site_parts.site_bar` and `site_parts.site_foot` build them for every page, so a page
never writes its own. The header: the ring and the group's name (the way home), the four places of the site (Beta
products, Tools, Projects, Join us; the current one carries `aria-current="page"`), then the controls at the top right.
Under 860 pixels the places move to a second row under a hairline. The footer: who signs the page and where else to find
the group on the left, three short lists of places on the right (What we make, The group, In the open), then the lines
every page owes its sources and its readers. A tool page sets `--bar-max` and `--bar-gutter` so both line up with the
tool between them.

## The header controls

The language menu and larger text sit together at the top right of the header of every page (`site_parts.CONTROLS`):

- **Globe language menu** (replaces the `EN | 日本語` pill, 2026-12-10): one globe button that shows the current language
  (`EN`, `日本語`) and opens a list of the site's languages, each named in its own language (English, 日本語) and the current
  one checked. Choosing one opens the same page in that language (`?lang=ja`) and keeps the choice in `localStorage`
  (`ows-lang`) on this device. A `?lang=` address that somebody opens counts for that visit only (`sessionStorage`), so
  the plain address stays English for everyone who has not picked another language. It is a disclosure: a real button with `aria-expanded`, the list of buttons
  under it, the arrow keys move in the list, Escape or a click elsewhere closes it and focus returns to the globe. The
  languages come from `site_parts.LANGS`, so another language is one more entry there plus its strings file
  (`frontends/i18n/<code>.json`); `tests/test_design.py` checks both.
- `Aa+ Larger text`: a toggle. On, the whole page is zoomed by a quarter, secondary text turns full ink, and lines and
  targets get more room. The choice is kept in `localStorage` (`ows-text`); `?text=large` opens a page in the mode
  without storing it. It works the same in Japanese. Below 1024 pixels the button shows `Aa+` and keeps its full name
  for screen readers.
- Both controls are rectangles with a 1 pixel outline (`--r-ctl`). Under 860 pixels they stay on the first row at the
  right, beside the name, and the places of the site go below. Under 600 pixels in larger text the controls take the
  first row and the name the second.
- The Study Workspace keeps its own three-way language switch (日本語, EN, 日英) and its own larger text rules, in the
  same top right place, drawn like the shared controls (ink outline, small corners, the current choice filled with ink).

**Decision (2026-11-25):** "fixed in the top right corner" means a fixed place, not `position: fixed`. A floating cluster
would cover reading text on a 320 pixel phone and fight the workspace's full-height layout and the updates notice. The
controls are the first thing at the top right of every page, the same on every page.

## Checks

`make check` runs `scripts/check_design.py`:

- every built page (`site/`, except the `/ja/` redirects and `review-send/`) has the controls (`data-ows-controls` with a
  `data-ows-control="lang"` and a `data-ows-control="big"`) and the tokens;
- every color literal in the group's pages, the shared chrome, `design/` and new files is a value from `tokens.css`; the
  older tool files may not add any (see `color-baseline.json`).

`tests/test_design.py` computes the contrast of every text pair in both themes (AA: 4.5 to 1 for text, 3 to 1 for focus
rings). `scripts/ship_site.py` runs the lint again on the build it releases. The layout check at nine widths runs on
staging (`make stage`).

## Redesign, 2026-12-14

The group's owner asked that the site stop looking "bubbly, weak, and unprofessional" and read as a digital ministry
group that works together online. What changed in the system, and holds for every page from here on:

1. **Shape.** Pills, rounded cards and icon tiles are gone: rectangles with small corners (Shape, above).
2. **Lists.** Bordered white cards became ruled rows (`ows-cards`, `ows-index`, `ows-defs`).
3. **Type.** A real scale for group pages, from 18 pixel text to a 76 pixel statement.
4. **Width.** One 760 pixel column became the 1200 pixel site grid, with full-width bands on the home page.
5. **Color.** Paper, ink and navy, the deep band, and one signal color.
6. **Header and footer.** A site header with the places of the site, and a footer in columns (`chrome.css`).
7. **Buttons.** One main button a section; any other way on is an outline button or a marker link (`ows-go`).
8. **The home page.** The statement of what the group is, the horizon, one verse to try, real pictures of the two
   products (components.md).
9. **Motion.** The marker stroke under a pointer, larger parts that arrive once, and the horizon ring.

## Audit, 2026-11-25 (what the system replaced)

What the site did before this folder existed, and what changed:

1. **Three palettes.** The shared chrome (`build_site.py`) set paper `#f3f1f1` and accent `#0069a8`; the tool shelf and the
   tool templates set their own (`#f3f5f7`, `#2f62ad`); the Study Workspace sets a third (`#f6f4ee`, `#1d5fa8`). The chrome's
   came last, so it is what rendered on the tool pages and the group pages. Those rendered values are now `tokens.css`.
   The template palettes are dead code under the tokens and stay counted in the baseline; the workspace kept its own
   palette for the app until 2026-11-28 (see the update below).
2. **Hard-coded colors** on the group pages (navy `#1f3a5f` buttons), the tool shelf's workspace card, the feedback button
   and the updates notice. All now come from tokens (`--brand`, `--feature-*`, `--ows-*`).
3. **Controls in different places.** On tool pages the language and text buttons wrapped below the home link on phones;
   on the workspace the text button sat at the left and the language switch at the right. Now both are top right everywhere.
4. **A single language toggle** (`日本語` that became `English`). Now two buttons with the current one pressed.
5. **The home icon** grew to the tool's SVG size on some tool pages. It is fixed at 18 pixels.
6. **Fonts.** No Hebrew face in the shared styles; the shelf named IBM Plex Sans, which the site never loaded. Now one stack
   per script in `tokens.css`.
7. **Focus rings** of 2 and 3 pixels in three colors. New work uses `--focus-width` and `--focus`.
8. **The updates notice's focus ring** was dark blue on dark navy in dark mode; it is now amber there.
9. **Radius** varied (12, 16, 24 pixels) without a rule. The rule is above (Shape; made nearly square on 2026-12-14).

**Update, 2026-11-28: the Study Workspace joined the system.** Its own palette (warm paper `#f6f4ee`, accent `#1d5fa8`, its
own slice and draft colors) is gone: `frontends/workspace/app.css` sets no color value, only aliases of the tokens, in
light and dark, and is no longer in the baseline. The colors it needed that had no token (the study marks, `--ok`,
`--accent-soft`, `--field-line`) were added to `tokens.css` with their contrast tested. Its tiles (dockview) take paper,
sheet, ink and rules from the tokens. Its type floor is 14 pixels except furigana, which is half the size of the text
it reads. Its many buttons became a version picker in each text tile, four menus in the rail and one options menu a
tile (`ows-select`, `ows-more`). Still its own: the tile and tab geometry, and the Word Study rings.

Known gap, left as it is: the tool templates' own styles (counted in the baseline). The Freedom Bible review page
(`jpnm-review/`) was the other one; since 2026-12-05 every release builds it from `scripts/build_public_review.py` with the
shared header controls, and since 2026-12-08 it has its own canonical address, link card and Japanese name.

## Format

Tokens are CSS custom properties, the web's own standard, so pages need no build step to use them. The W3C Design
Tokens Community Group JSON format was considered; it would add a converter for one site with no other consumer.
If a second consumer appears (a native app, a slide template), generate that format from `tokens.css`.
