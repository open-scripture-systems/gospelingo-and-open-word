# How a change reaches the live site

    make check      tests, then every permanent link on the live site (links.json, docs/LINKS.md)
    make preview    the whole site on this Mac at http://127.0.0.1:8778/ (workspace included, feedback button in preview mode)
    make ui-check   the group's pages on that preview, English and Japanese, nine widths: cut or wrapped labels, covered text
    make ship-dry   rehearse a release: build, test, lay the new parts over a fresh copy of the live site, push nothing
    make stage      the same build and overlay, pushed to staging, then every permanent link and the layout check there
    make ship       the only way to release; refuses without OWS_SHIP=yes, and unless this commit is what is on staging

## From main to staging to the live site

- **main is the one line.** Every change comes in as a pull request into main, is reviewed, fixed and merged. The live
  site is built only from main.
- **Staging** is https://open-scripture-systems.github.io/staging/ (repo open-scripture-systems/staging, GitHub Pages,
  free, public). `make stage` builds main exactly as a release would, lays it over a fresh copy of the live site, marks
  every page noindex with a red STAGING bar, force-pushes one commit, waits for Pages, checks every permanent link with
  `check_links.py --site`, then runs the layout check (`scripts/stage_layout.py`: nine widths, English and Japanese).
  Staging is public, so it follows the same content rules as the live site: no copyrighted text, never a `--preview` or
  `--with` build that a release would not make. Don't submit the feedback button there: staging
  is wired to the real endpoints.
- **Applications** are closed for now (2026-12-23): a small group does the work, and /join/ asks for feedback. To bring the
  ways to join and the application page back, revert the commit "Join page: no applications for now, ask for feedback"; it
  holds the pages, the code, the tests and every translation. /join/apply/ is a permanent address and leads to /join/ until then.
- **Production** waits until the maintainer has seen the staging link and the checks and said yes. Then
  `OWS_SHIP=yes make ship` (with the same OWS_* flags as the stage run). The release refuses if the tree is dirty, if
  HEAD is not the commit last staged from this checkout, or if the flags differ; it checks every permanent link live
  and rolls back on failure.

## What a release leaves alone

A release lays the new parts over the live site (scripts/site_overlay.py) and leaves the live tool pages and
their data as they are. The commentaries are left out of the public workspace until their printing is traced, and the
machine alignment goes in only with OWS_DRAFT=1, where the page starts with the draft banner showing.
