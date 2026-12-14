# Open Scripture Systems design system

Every page of https://open-scripture-systems.github.io/ follows this folder. Use what is here; do not invent new colors,
fonts, sizes or controls. If something is missing, add it here first (token, component, gallery example), then use it.

| File | What it is |
|---|---|
| `tokens.css` | The one source of truth: every color (light and dark), font, type size, space, radius, focus ring and touch size. |
| `components.css` | Shared classes (`ows-` prefix) for hand-written pages and the Study Workspace: buttons, cards, verse blocks, word chips, labels, tables, select, menu, notes, draft banner, feature panel. |
| `motion.css` | How things move: page changes, sections that rise into view, pressed controls, lesson steps and answers. Durations only from the tokens. |
| `components.md` | Each component: when to use it, its markup, its accessibility rules. |
| `gallery.html` | Live examples of everything. Published at `/design/` with the real header and footer. |
| `color-baseline.json` | Colors outside the tokens still left in older tool files. The numbers may only go down. |

## Principles

1. **The reader first, in every language of the site.** Every page works in English and Japanese, and in larger text,
   from the same two controls in the same place, the top right corner: the globe language menu and larger text.
   Spanish, Chinese and French use the same menu and the same pages (see "Languages" below).
2. **Say what a text is, not how it was made.** Bible text, words a translation added and places where sources disagree are
   labelled with a word, never by color alone. Pages do not say whether a computer or AI helped make something: no
   "machine-made", "AI", "not checked" or "unverified" notes, banners, badges or tooltips (Kentaro, 2026-12-10: "it just
   makes it look bad"). The one status label is Draft, and only on a whole course or text in another language or a
   dialect that its speakers have not yet reviewed (the dialect drafts; the Urdu, Spanish and Chinese courses; the
   site's own text in Spanish, Chinese and French), in the course picker or on that text (for the site's text: one
   line under the header, components.md, "Draft line of a language"), never on a project card. Credits and licence lines stay as each licence asks. Never
   say "reviewed" or "human translated" where it is not true: say nothing instead. `tests/test_no_ai_labels.py` checks.
3. **Quiet and readable.** Paper and ink, one accent color, lines no longer than about 62 characters, text never smaller
   than 14 pixels.
4. **Nothing invented per page.** A page uses tokens and components. A new need becomes a new token or component here.
5. **Accessible by default.** WCAG AA contrast in both themes, every control reachable by keyboard with a visible focus
   ring, a name for screen readers, touch targets of 44 pixels, and no sideways scrolling from 320 to 2560 pixels wide.

## When to use what

- **A page many people will use** (a guide, a project page, a form page) is a page on the site, built by
  `scripts/build_site.py`, never a claude.ai artifact. Artifacts are for a few people only.
- **A reading page** (like Join us, the Lab, sources): `<body class="ows-page">`, content in `<div class="wrap">`,
  components from `components.css`. Add it to the page list in `build_site.py` (`OTHER_PAGES` for a file anywhere in the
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
  Study marks (the verse in view, the word picked, differences, note highlights): `--mark-*`, `--hl-*`, `--accent-soft`;
  checked by a person: `--ok`; the border of an input, select or button: `--field-line`.
- **Many choices:** show the current one and keep the rest one step away: `ows-select` for one choice from a list,
  `ows-more` for a named group that opens in place (see `components.md`). Search first, then one level of menus.
- **Type:** `--body` for text, `--display` for headings, `--font-ui` for controls and labels, `--greek`, `--hebrew`, `--urdu` (Urdu Bible text, right to left; `--urdu-naskh` is its flatter "clearer letters" face),
  `--ja-serif` (Japanese Bible text), `--ja-sans` (Japanese interface), `--zh-sans` (Chinese interface, Simplified),
  `--mono` (Strong's numbers, codes).
  Sizes: `--fs-sm` 14 (the floor), `--fs-base` 16, `--fs-md` 18, `--fs-lg` 22, `--fs-xl` 28, `--fs-display` 30 to 46.
- **Space:** `--sp-1` to `--sp-8` (4, 8, 12, 16, 24, 32, 40, 56). Widths: `--col-max` 760 for reading, `--page-max` 1180 for tools.
- **Controls:** `--ctl` (drawn height of a button), `--ctl-pad` (its side padding), `--gap-ctl` (space between controls
  and between the rows of a bar): 44, 14 and 8, and on phones up to 600 pixels 36, 8 and 4, so bars take less of a small
  screen. The touch area never shrinks: `--tap` (44) through `.ows-hit` (components.md, Buttons).
- **Motion:** only `--motion-fast` (150 ms), `--motion-slow` (300 ms) and `--motion-turn` (4 s, the ring mark only), all 0
  when the reader asks for less motion, and only the parts in `motion.css` (components.md, Motion). Nothing loops,
  bounces or hides content, and nothing plays by itself except the one turn of the ring on the home page. Every ring
  mark turns once under a pointer or on keyboard focus of its link: put `ows-ring` on the element around the ring image
  and nothing else; a mark with a letter is `ows-ringmark`, so its letter stays upright (components.md, Motion).
- **Shape:** `--r-md` 12 for cards, `--r-lg` 16 for boxes, `--r-xl` 24 for tool panels, `--r-pill` for buttons and chips.

## The header controls

The language menu and larger text sit together at the top right of the header of every page (`site_parts.CONTROLS`):

- **Globe language menu** (replaces the `EN | 日本語` pill, 2026-12-10): one globe button that shows the current language
  (`EN`, `日本語`) and opens a list of the site's languages, each named in its own language (English, 日本語) and the current
  one checked. Choosing one opens the same page in that language (`?lang=ja`) and keeps the choice in `localStorage`
  (`ows-lang`) on this device, as before. It is a disclosure: a real button with `aria-expanded`, the list of buttons
  under it, the arrow keys move in the list, Escape or a click elsewhere closes it and focus returns to the globe. The
  languages come from `site_parts.LANGS`, so another language is one more entry there plus its strings file
  (`frontends/i18n/<code>.json`); `tests/test_design.py` checks both.
- `Aa+ Larger text`: a toggle. On, the whole page is zoomed by a quarter, secondary text turns full ink, and lines and
  targets get more room. The choice is kept in `localStorage` (`ows-text`); `?text=large` opens a page in the mode
  without storing it. It works the same in Japanese. Below 600 pixels the button shows `Aa+` and keeps its full name for
  screen readers.
- Below 480 pixels (600 in larger text) the header stacks: the controls stay on the first row at the right, the home
  button and name go below them.
- The Study Workspace keeps its own three-way language switch (日本語, EN, 日英) and its own larger text rules, in the
  same top right place, drawn like the shared controls (ink outline, pill shape, the current choice filled with ink).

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
9. **Radius** varied (12, 16, 24 pixels) without a rule. The rule is above (Shape).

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
