#!/usr/bin/env bash
# make_reel.sh <spec.tsv> <out.mp4> [cover.jpg]
# Builds a 1080x1920 30fps H.264/AAC (silent) reel from still photos + bold captions.
# Spec columns (TAB separated): image  seconds  label  headline(\n=newline)  dim
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p "$(dirname "${2:?out.mp4}")"
SPEC="${1:?spec.tsv}"; OUT="${2:?out.mp4}"; COVER="${3:-}"
FONT="$PWD/fonts/BarlowCondensed-Bold.ttf"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
i=0; : > "$TMP/list.txt"
while IFS=$'\t' read -r img secs label head dim; do
  [[ -z "${img:-}" || "$img" == \#* ]] && continue
  i=$((i+1)); n=$(python3 -c "print(int(round($secs*30)))")
  printf '%s' "$label" > "$TMP/l$i.txt"
  printf '%b' "$head" > "$TMP/h$i.txt"
  # auto-size headline so the longest line fits the 900px safe width
  FS=$(python3 -c "L=max(len(x) for x in open('$TMP/h$i.txt').read().split('\n'));print(int(min(190,900/(L*0.47))))")
  # label sits above the headline; headline vertically centred a bit above middle (safe zone y 300-1500)
  ffmpeg -nostdin -y -loglevel error -loop 1 -i "$img" -frames:v 1 \
    -vf "scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880" "$TMP/bg$i.png"
  ffmpeg -nostdin -y -loglevel error -loop 1 -framerate 30 -i "$TMP/bg$i.png" -t "$secs" \
    -vf "zoompan=z='min(1+0.0009*on,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=$n:s=1080x1920:fps=30,\
drawbox=x=0:y=0:w=iw:h=ih:color=black@${dim:-0}:t=fill,\
drawtext=fontfile='$FONT':textfile='$TMP/l$i.txt':fontsize=64:fontcolor=#FFD60A:box=1:boxcolor=black@0.7:boxborderw=22:x=(w-text_w)/2:y=420,\
drawtext=fontfile='$FONT':textfile='$TMP/h$i.txt':fontsize=$FS:line_spacing=10:fontcolor=white:borderw=8:bordercolor=black:shadowcolor=black@0.6:shadowx=5:shadowy=5:box=1:boxcolor=black@0.45:boxborderw=34:text_align=center:x=(w-text_w)/2:y=(h-text_h)/2-60,\
drawtext=fontfile='$FONT':text='@our_torontonews':fontsize=54:fontcolor=white@0.9:borderw=4:bordercolor=black:x=(w-text_w)/2:y=1470,\
fade=t=in:st=0:d=0.15,fade=t=out:st=$(python3 -c "print($secs-0.15)"):d=0.15,format=yuv420p" \
    -c:v libx264 -preset medium -crf 20 -r 30 "$TMP/c$i.mp4"
  echo "file '$TMP/c$i.mp4'" >> "$TMP/list.txt"
done < "$SPEC"
ffmpeg -nostdin -y -loglevel error -f concat -safe 0 -i "$TMP/list.txt" \
  -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=44100 -shortest \
  -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p -r 30 -profile:v high -level 4.1 \
  -c:a aac -b:a 128k -movflags +faststart "$OUT"
if [[ -n "$COVER" ]]; then ffmpeg -nostdin -y -loglevel error -ss "${COVER_AT:-11.5}" -i "$OUT" -frames:v 1 -q:v 3 "$COVER"; fi
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration -show_entries format=size -of compact "$OUT"
