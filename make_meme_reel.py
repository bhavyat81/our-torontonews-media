#!/usr/bin/env python3
"""Build a meme-style 1080x1920 30fps H.264 + silent AAC reel from video clips + timed captions.
Spec (TAB separated, '#' = comment):
  CLIP <path> <start_s> <dur_s>              one shot (trimmed from a clip)
  TEXT <from_s> <to_s> <y> <text>            caption on the last CLIP, times relative to the shot;
                                             y = top of the text block (keep 260..1400); '\\n' = new line
  COVER <seconds>                            cover frame time in the final reel
Usage: make_meme_reel.py spec.tsv out.mp4 [cover.jpg]
"""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
spec, out = sys.argv[1], sys.argv[2]; cover = sys.argv[3] if len(sys.argv) > 3 else None
FONT = os.path.join(here, "fonts", "Poppins-ExtraBold.ttf")
shots, cover_at = [], None
for line in open(spec, encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip() or line.startswith("#"): continue
    f = line.split("\t")
    if f[0] == "CLIP": shots.append({"path": f[1], "ss": float(f[2]), "dur": float(f[3]), "texts": []})
    elif f[0] == "TEXT": shots[-1]["texts"].append((float(f[1]), float(f[2]), int(f[3]), f[4].replace("\\n", "\n")))
    elif f[0] == "COVER": cover_at = float(f[1])
tmp = tempfile.mkdtemp(); parts = []
for i, s in enumerate(shots):
    vf = ["scale=1080:1920:force_original_aspect_ratio=increase", "crop=1080:1920", "fps=30",
          # subtle push-in
          f"zoompan=z='1+0.04*on/({s['dur']}*30)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30"]
    for j, (a, b, y, t) in enumerate(s["texts"]):
        tf = os.path.join(tmp, f"t{i}_{j}.txt"); open(tf, "w", encoding="utf-8").write(t)
        L = max(len(x) for x in t.split("\n"))
        fs = int(min(118, 930 / (L * 0.47)))      # auto-size: longest line fits ~930 px (Poppins ExtraBold ~0.5em/char)
        vf.append(f"drawtext=fontfile='{FONT}':textfile='{tf}':fontsize={fs}:line_spacing=12:"
                  f"fontcolor=white:borderw=8:bordercolor=black:shadowcolor=black@0.5:shadowx=3:shadowy=4:"
                  f"text_align=center:x=(w-text_w)/2:y={y}:enable='between(t,{a},{b})'")
    vf.append("format=yuv420p")
    p = os.path.join(tmp, f"s{i}.mp4"); parts.append(p)
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", str(s["ss"]), "-i", s["path"],
                    "-t", str(s["dur"]), "-an", "-vf", ",".join(vf), "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-r", "30", p], check=True)
lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-shortest",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
                "-profile:v", "high", "-level", "4.1", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
if cover:
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", str(cover_at or 1), "-i", out,
                    "-frames:v", "1", "-q:v", "3", cover], check=True)
subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,duration",
                "-show_entries", "format=size", "-of", "compact", out])
