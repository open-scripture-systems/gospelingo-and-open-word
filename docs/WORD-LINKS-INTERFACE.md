# Word links: the planned interface

On paper only; nothing here is built. A web component that shows a verse in any language and, when a word is tapped, the Greek or Hebrew word behind it.

**Why it is not a package yet.** The code is in `frontends/workspace/app.js` and `wordmenu.js`, which use the workspace's global `WS` object for
data, language and panels, and the links are made by scripts that are still changing.

**What exists** (searched 2026-12-23 on npm, GitHub and Hugging Face). Data: bcv-commons part-alignments, Clear-Bible Alignments. Format: the
[Scripture Burrito](https://docs.burrito.bible/) alignment flavor. Components: `@faith-tools/bible-sdk` and `interleaf-embed` show a passage; we did
not find, in their npm readmes, a tap that opens the original word. Before building, ask bible-sdk whether it would take this as an addition.

## Data: one verse

```json
{
  "ref": "JHN 3:16",
  "text": "神は世を愛した",
  "source": [{ "id": "n43003016005", "text": "θεὸς", "strong": "G2316", "lemma": "θεός", "gloss": "God" }],
  "links": [{ "span": [0, 1], "source": ["n43003016005"], "by": "machine", "checked": false }]
}
```

- `span` is a half-open range of UTF-16 units in `text`, so it works in scripts without spaces.
- `source` ids are MACULA's, so data from the sets above fits.
- `by` and `checked` are required. A link that no person has checked must say so on the screen; the component does it, not the page.
- A small reader turns Scripture Burrito alignment files into this shape. We do not define a new exchange format.

## Component

```html
<word-links lang="ja"></word-links>
<script type="module">
  import 'word-links';
  const el = document.querySelector('word-links');
  el.verse = verse;                                        // the object above
  el.addEventListener('word', (e) => e.detail.source);     // the source words of the tapped word
</script>
```

- `verse` in, a `word` event out, a `card` slot to replace the small card. No fetching, no storage, no global names.
- Words are buttons: keyboard, screen reader and Escape work.
- Look: CSS custom properties with defaults, so `design/tokens.css` is optional.

## Order of work

1. The open pull requests on word links land.
2. Move the reading of links out of `app.js` into the package, with the workspace using it from there.
3. Move the card out of `wordmenu.js`; Gospelingo uses the same component.
