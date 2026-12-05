#!/usr/bin/env bash
# Downloads fonts + Wikimedia Commons photos listed in assets.tsv into ./assets and ./fonts (skips existing).
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p assets fonts
UA="our-torontonews-bot/1.0 (https://github.com/bhavyat81/our-torontonews-media)"
[[ -s fonts/BarlowCondensed-Bold.ttf ]] || curl -fsSL -A "$UA" -o fonts/BarlowCondensed-Bold.ttf \
  https://raw.githubusercontent.com/google/fonts/main/ofl/barlowcondensed/BarlowCondensed-Bold.ttf   # SIL OFL 1.1
while IFS=$'\t' read -r f url rest; do
  [[ -z "${f:-}" || "$f" == \#* ]] && continue
  [[ -s "assets/$f" ]] || { curl -fsSL -A "$UA" -o "assets/$f" "$url"; sleep 1; }
done < assets.tsv
ls -la assets fonts
