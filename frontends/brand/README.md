# Brand files

The Open Scripture Systems ring logo: a thick "O" made of the word "word" in six scripts (Greek ΛΟΓΟΣ,
Hebrew דבר, Aramaic ܡܠܬܐ in Syriac script, 御言葉, みことば, コトバ). Chosen 2026-11-23.

Built from real fonts (SIL Open Font License) and outlined, by `build_logo.py` in the private planning repo
(claude-master-index, private/scripture-systems/logo). Copy new versions here rather than editing these files.

`scripts/site_parts.py` (`BRAND_HEAD`, `copy_brand`) puts the icons, manifest and link-preview image at the site
root and the marks in `brand/`.

The pages show `oss-mark-sm.svg` and `oss-mark-sm-dark.svg`: the same drawing exported by the same build for small
sizes (whole-unit coordinates, merged paths), 36 KB instead of 99 KB. `oss-mark.svg` and `oss-mark-dark.svg` stay for
anyone who links to them and for large use.

`mark-g.svg` and `mark-o.svg` (and `-dark`) are that ring plus one letter. The pages do not show them: they lay the
letter alone (`brand/letter-g.svg`, `letter-o.svg` and `-dark`, made by `site_parts.copy_brand` at each build, not kept
here) over the plain ring, so the ring can turn while the letter stays upright (`ows-ringmark`, design/components.md).
The mark files stay for the link-preview cards.

## Link-preview cards (`og/`)

One 1200 by 630 card per product and language (Kentaro, 2026-12-10): `gospelingo-<lang>`, `openword-<lang>` and
`oss-<lang>` for English, Japanese and Spanish (the group's English card stays `og-image.png`). Each is the product's
mark (`mark-g.svg`, `mark-o.svg`, `oss-mark-sm.svg`), its name, tagline and one line, built by `scripts/build_og.py`.
The site serves them at `/og/`; `site_parts.og_image` picks the card for each page and for its `/ja/` link. Chinese
(Simplified) cards are written in the script and made once an open Chinese font is in the font folder.

## LinkedIn [in] logo (`linkedin/`)

LinkedIn's own [in] logo files, unaltered, from https://brand.linkedin.com/downloads (the in-logo zip), used on
the site after the group's owner accepted LinkedIn's brand terms on 2026-12-10: `InBug-Black.png` on the light theme,
`InBug-White.png` on the dark one (`site_parts.social`), and `LI-In-Bug.png` (LinkedIn blue) kept for a solid white
background. Shown at 21 pixels tall, the minimum LinkedIn names for its [in] logo on screen
(https://brand.linkedin.com/linkedin-logo), with clear space of one [in] width between it and its name. Never recolour,
crop, stretch or redraw them; take a new version from the download page instead.
