#!/usr/bin/env bash
# make_reel.sh <meme-spec.tsv> <out.mp4> [cover.jpg]
# Daily meme Reel builder (current approach): GenerateVideo clips + timed meme captions -> 1080x1920 30fps H.264 + silent AAC.
# Spec format: see make_meme_reel.py (CLIP / TEXT / COVER lines). Old photo/Commons builder: make_reel_photos.sh (needs credits, don't use).
# Also writes upload/<file>.b64.partNN chunks so the GitHub connector (text-only) can push the binary; the Action decodes them.
set -euo pipefail
cd "$(dirname "$0")"
SPEC="${1:?meme-spec.tsv}"; OUT="${2:?out.mp4}"; COVER="${3:-}"
python3 make_meme_reel.py "$SPEC" "$OUT.tmp.mp4" ${COVER:+"$COVER"}
# re-encode to keep it ~5 MB (fewer upload chunks)
ffmpeg -nostdin -y -loglevel error -i "$OUT.tmp.mp4" -c:v libx264 -preset slow -crf 23 -profile:v high -level 4.1 \
  -pix_fmt yuv420p -r 30 -c:a copy -movflags +faststart "$OUT" && rm -f "$OUT.tmp.mp4"
mkdir -p upload
for f in "$OUT" ${COVER:+"$COVER"}; do
  b=$(basename "$f"); rm -f upload/"$b".b64.part*
  base64 -w 76 "$f" | split -l 30000 -d -a 2 - upload/"$b".b64.part
  cat upload/"$b".b64.part* | base64 -d | cmp - "$f"
done
ls -la "$OUT" upload/
