#!/bin/sh
# Make the small demo films for the site from the full-size originals: 1280x720, the same pictures, length and sound.
#
#   sh scripts/small_demo.sh <folder with the original demo-en.mp4 and demo-ja.mp4>
#
# Writes frontends/home/demo/demo-en.mp4 and demo-ja.mp4 (not in git). The sound is copied, not encoded again.
# CRF 30 is the smallest size at which the Greek, the grammar codes and the furigana on the film stay clear (2027-01-01).
set -eu
from=${1:?give the folder with the original films}
out=$(cd "$(dirname "$0")/.." && pwd)/frontends/home/demo
[ "$(cd "$from" && pwd)" != "$out" ] || { echo 'keep the originals outside frontends/home/demo'; exit 1; }
trap 'rm -f "$out/part-en.mp4" "$out/part-ja.mp4"' EXIT
for l in en ja; do
  ffmpeg -nostdin -v error -y -i "$from/demo-$l.mp4" -map 0:v -map 0:a -vf scale=1280:720:flags=lanczos \
    -c:v libx264 -preset veryslow -crf 30 -g 300 -pix_fmt yuv420p -c:a copy -movflags +faststart "$out/part-$l.mp4"
  mv "$out/part-$l.mp4" "$out/demo-$l.mp4"
  ls -l "$out/demo-$l.mp4"
done
