#!/usr/bin/env bash
# fs_get.sh <freesound page url> <local-name>
# Verifies the sound page says Creative Commons 0 (publicdomain/zero) and no other CC licence, downloads the HQ preview mp3
# to sounds/<local-name>.mp3 and records it in sounds/LICENSES.tsv.  Exits 1 if not CC0.
set -euo pipefail
cd "$(dirname "$0")"; url="$1"; name="$2"; mkdir -p sounds
page=$(curl -s -A "Mozilla/5.0" "$url")
if ! grep -q 'publicdomain/zero/1.0' <<<"$page" || grep -qE 'creativecommons.org/licenses/(by|by-nc|by-sa|sampling)' <<<"$page"; then
  echo "NOT CC0: $url" >&2; exit 1; fi
mp3=$(grep -oE 'https://cdn.freesound.org/previews/[^"]+-hq\.mp3' <<<"$page" | head -1)
title=$(grep -oE '<title>[^<]*' <<<"$page" | sed 's/<title>//; s/ - Freesound//' | head -1)
author=$(sed -E 's|.*/people/([^/]+)/sounds/.*|\1|' <<<"$url")
curl -s -A "Mozilla/5.0" -o "sounds/$name.mp3" "$mp3"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "sounds/$name.mp3")
[[ -f sounds/LICENSES.tsv ]] || printf 'file\ttitle\tauthor\tlicense\tpage\tchecked\n' > sounds/LICENSES.tsv
grep -q "^$name.mp3	" sounds/LICENSES.tsv || printf '%s\t%s\t%s\tCC0 1.0 (Freesound)\t%s\t%s\n' "$name.mp3" "$title" "$author" "$url" "$(date +%F)" >> sounds/LICENSES.tsv
echo "OK $name.mp3 ${dur}s  $title"
