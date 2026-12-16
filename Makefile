PY ?= python3

# A machine may add its own checks before staging and release without putting them in this public file:
# $(HOME)/.config/open-scripture-systems/local.mk can set INPUTS_CHECK (for example a command that stops when a gitignored
# build input in data/raw is missing or a dead link, which would drop a text from the built site). Unset, nothing runs.
-include $(HOME)/.config/open-scripture-systems/local.mk
INPUTS_CHECK ?=

.PHONY: check inputs pages site preview stage stage-layout ship ship-dry ui-check

inputs:
	$(if $(strip $(INPUTS_CHECK)),$(INPUTS_CHECK),@true)

# Producers run first: export_compare.py and export_reader.py read frontends/lexicon.json and hlexicon.json, which
# these two write. A bare glob ran compare first on a fresh clone and failed. tests/test_pages_order.py guards this.
EXPORT_FIRST = scripts/export_lexicon.py scripts/export_hlexicon.py

# Every generated page, fresh from this commit and the data in data/: the tool data (scripts/export_*.py), the tool pages
# (build_pages.py, build_variants.py) and site/. These outputs are not in git, so a checkout that was built before another
# change landed still holds the old pages; a release from it would put the old pages back on the live site, and the tests
# would read the old site/. Staging and release run this first. Not rebuilt here: frontends/workspace/data
# (scripts/build_workspace.py, slow; see README).
pages:
	@for s in $(EXPORT_FIRST) $(filter-out $(EXPORT_FIRST),$(wildcard scripts/export_*.py)); do $(PY) $$s >/dev/null || { echo "failed: $$s"; exit 1; }; done
	$(PY) scripts/build_pages.py >/dev/null
	$(PY) scripts/build_variants.py >/dev/null
	$(PY) scripts/build_site.py --draft >/dev/null

# Tests, the design system lint (design/README.md), then every permanent link (links.json) on the live site and the shared artifact links.
check:
	$(PY) -m unittest discover -s tests
	$(PY) scripts/check_design.py
	$(PY) scripts/check_lessons.py
	$(PY) scripts/check_links.py

# The whole site in site/ (needs the exports and build_pages.py first, see README). Draft alignment labelled.
site:
	$(PY) scripts/build_site.py --draft

# The site on this Mac only, with the feedback button in preview mode: http://127.0.0.1:8778/
preview:
	$(PY) scripts/build_site.py --draft --preview --with denmo
	$(PY) -m http.server 8778 --bind 127.0.0.1 --directory site

ship-dry:
	$(PY) scripts/ship_site.py --dry-run

# The group's own pages (the ones people read first) in English and Japanese at nine widths, in dark mode: clipped or wrapped
# labels, covered text, sideways scroll, English left on a Japanese page. Needs the site served at URL (make preview) and Chrome.
# UI_PAGES= (empty) checks every page, tools too, which takes about 25 minutes.
URL ?= http://127.0.0.1:8778
UI_PAGES ?= /,/languages/,/lessons/,/join/,/why/,/revival/,/updates/,/lab/translation-system/,/lab/translation-benchmark/
ui-check:
	node --experimental-websocket scripts/ui_check.mjs $(URL) $(if $(UI_PAGES),--pages $(UI_PAGES)) --out $(or $(UI_OUT),preview/ui-check)

# Staging: the same build and overlay as a release, pushed to https://open-scripture-systems.github.io/staging/,
# then every permanent link and the layout check (nine widths, English and Japanese) against it. Needs no approval.
stage: inputs pages check
	OWS_CHECKED=1 $(PY) scripts/ship_site.py --stage
	$(PY) scripts/stage_layout.py

stage-layout:
	$(PY) scripts/stage_layout.py

# The only way to release the site. Refuses without OWS_SHIP=yes, which is set only after Kentaro approved what is new
# on staging, and refuses unless this commit, with these flags, is what make stage last put on staging.
ship: inputs pages check
	OWS_CHECKED=1 $(PY) scripts/ship_site.py
