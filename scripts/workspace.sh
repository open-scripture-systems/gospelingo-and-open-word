#!/bin/sh
# Build the study workspace data and serve it on this machine only.
#   scripts/workspace.sh          build, then serve http://127.0.0.1:8777/
#   PORT=9000 scripts/workspace.sh
# Nothing is downloaded and nothing is published. See SOURCES.md.
set -e
cd "$(dirname "$0")/.."
# --draft-alignment puts the unverified Kougo-yaku alignment into the data, for this machine only.
PYTHONPATH=src python3 -m ows.bsb   # the one BSB text, in the shape the next step reads
OWS_BSB=data/raw/bsb/BSB.json python3 scripts/build_workspace.py --review-sheet --draft-alignment
echo "Open http://127.0.0.1:${PORT:-8777}/  (Ctrl-C to stop)"
exec python3 -m http.server "${PORT:-8777}" --bind 127.0.0.1 --directory frontends/workspace
