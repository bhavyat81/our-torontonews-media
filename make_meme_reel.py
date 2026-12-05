#!/usr/bin/env python3
"""Build a meme-style 1080x1920 30fps H.264 + AAC reel from GenerateVideo clips, timed captions, licensed music + SFX.
Spec (TAB separated, '#' = comment). Times in seconds.
  CLIP  <path> <start> <dur> [hold]        one shot trimmed from a clip; hold = freeze the last frame N s (optional)
  TEXT  <from> <to> <y> <text>             caption on the last CLIP, times relative to that shot; y = top of text block
                                           (260..1300, top 250 / bottom 400 px stay clear); '\\n' = new line
  MUSIC <file> <at> <from> <dur> <lufs> [fade_out_s]   background track (vetted CC0/Pixabay file in sounds/), ~-18 LUFS
  SFX   <file> <at> <lufs> [from] [dur]                sound effect at reel time <at>; ~-16..-12 LUFS so it sits over music
  CLIPAUDIO <lufs>                         keep the clips' own (vetted: no speech, noise-like) audio, mixed low (~-30)
  COVER <seconds>                          cover frame time in the final reel
Final mix: loudnorm (2-pass) to -14 LUFS integrated, true peak <= -1.5 dBTP. No MUSIC/SFX -> silent track.
Usage: make_meme_reel.py spec.tsv out.mp4 [cover.jpg]
"""
import json, os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
spec, out = sys.argv[1], sys.argv[2]; cover = sys.argv[3] if len(sys.argv) > 3 else None
FONT = os.path.join(here, "fonts", "Poppins-ExtraBold.ttf")
def run(cmd, **kw): return subprocess.run(cmd, check=True, **kw)
def ff(*a): run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *a])
shots, music, sfx, clipaudio, cover_at = [], [], [], None, None
for line in open(spec, encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip() or line.startswith("#"): continue
    f = line.split("\t")
    if f[0] == "CLIP": shots.append({"path": f[1], "ss": float(f[2]), "dur": float(f[3]),
                                     "hold": float(f[4]) if len(f) > 4 and f[4] else 0.0, "texts": []})
    elif f[0] == "TEXT": shots[-1]["texts"].append((float(f[1]), float(f[2]), int(f[3]), f[4].replace("\\n", "\n")))
    elif f[0] == "MUSIC": music.append({"file": f[1], "at": float(f[2]), "from": float(f[3]), "dur": float(f[4]),
                                        "lufs": float(f[5]), "fade": float(f[6]) if len(f) > 6 else 0.5})
    elif f[0] == "SFX": sfx.append({"file": f[1], "at": float(f[2]), "lufs": float(f[3]),
                                    "from": float(f[4]) if len(f) > 4 and f[4] else 0.0,
                                    "dur": float(f[5]) if len(f) > 5 and f[5] else None})
    elif f[0] == "CLIPAUDIO": clipaudio = float(f[1])
    elif f[0] == "COVER": cover_at = float(f[1])
tmp = tempfile.mkdtemp()

# ---------- video ----------
parts = []
for i, s in enumerate(shots):
    total = s["dur"] + s["hold"]
    vf = ["scale=1080:1920:force_original_aspect_ratio=increase", "crop=1080:1920", "fps=30"]
    if s["hold"]: vf.append(f"tpad=stop_mode=clone:stop_duration={s['hold']}")
    vf.append(f"zoompan=z='1+0.05*on/({total}*30)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30")
    for j, (a, b, y, t) in enumerate(s["texts"]):
        tf = os.path.join(tmp, f"t{i}_{j}.txt"); open(tf, "w", encoding="utf-8").write(t)
        L = max(len(x) for x in t.split("\n"))
        fs = int(min(118, 930 / (L * 0.47)))      # auto-size: longest line fits ~930 px
        vf.append(f"drawtext=fontfile='{FONT}':textfile='{tf}':fontsize={fs}:line_spacing=12:"
                  f"fontcolor=white:borderw=8:bordercolor=black:shadowcolor=black@0.5:shadowx=3:shadowy=4:"
                  f"text_align=center:x=(w-text_w)/2:y={y}:enable='between(t,{a},{b})'")
    vf.append("format=yuv420p")
    p = os.path.join(tmp, f"s{i}.mp4"); parts.append(p)
    ff("-ss", str(s["ss"]), "-i", s["path"], "-t", str(s["dur"]), "-an", "-vf", ",".join(vf),
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30", "-t", str(total), p)
    s["total"] = total
lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
video = os.path.join(tmp, "video.mp4"); ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video)
T = sum(s["total"] for s in shots)

# ---------- audio ----------
def loudness(path, ss=0.0, dur=None):
    """integrated LUFS of a (segment of a) file; falls back to RMS dB for very short sounds."""
    base = ["ffmpeg", "-nostdin", "-ss", str(ss), "-i", path] + (["-t", str(dur)] if dur else [])
    e = subprocess.run(base + ["-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    if m and float(m[-1]) > -70: return float(m[-1])
    e = subprocess.run(base + ["-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"mean_volume: (-?[\d.]+) dB", e)[-1])
inputs, chains, labels = [], [], []
def add(path, ss, dur, at, target, fade_in=0.0, fade_out=0.0):
    k = len(labels); g = target - loudness(path, ss, dur)
    inputs.extend(["-ss", str(ss)] + (["-t", str(dur)] if dur else []) + ["-i", path])
    c = f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g:.2f}dB"
    if fade_in: c += f",afade=t=in:d={fade_in}"
    if fade_out and dur: c += f",afade=t=out:st={max(0, dur - fade_out):.3f}:d={fade_out}"
    c += f",adelay={int(at * 1000)}:all=1[a{k}]"; chains.append(c); labels.append(f"[a{k}]")
for m in music: add(m["file"], m["from"], m["dur"], m["at"], m["lufs"], 0.05, m["fade"])
for s in sfx: add(s["file"], s["from"], s["dur"], s["at"], s["lufs"])
if clipaudio is not None:
    # concatenate each shot's own audio (padded with silence over holds) into one bed
    bed_parts = []
    for i, s in enumerate(shots):
        bp = os.path.join(tmp, f"ca{i}.wav"); bed_parts.append(bp)
        ff("-ss", str(s["ss"]), "-i", s["path"], "-t", str(s["dur"]), "-vn", "-af",
           f"aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={s['total']},afade=t=out:st={max(0, s['dur'] - 0.15)}:d=0.15", bp)
    bl = os.path.join(tmp, "bed.txt"); open(bl, "w").write("".join(f"file '{p}'\n" for p in bed_parts))
    bed = os.path.join(tmp, "bed.wav"); ff("-f", "concat", "-safe", "0", "-i", bl, bed)
    add(bed, 0, T, 0, clipaudio)
mix = os.path.join(tmp, "mix.wav")
if labels:
    fc = ";".join(chains) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{T},apad=whole_dur={T}[mx]"
    ff(*inputs, "-filter_complex", fc, "-map", "[mx]", "-ar", "48000", mix)
    e = subprocess.run(["ffmpeg", "-nostdin", "-i", mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    mix2 = os.path.join(tmp, "mix2.wav"); ff("-i", mix, "-af", ln + ",alimiter=limit=0.84:level=false", "-ar", "48000", mix2); mix = mix2
else:
    ff("-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=48000", "-t", str(T), mix)
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
ff("-i", video, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
   "-pix_fmt", "yuv420p", "-r", "30", "-profile:v", "high", "-level", "4.1", "-c:a", "aac", "-b:a", "192k",
   "-ar", "48000", "-shortest", "-movflags", "+faststart", out)
if cover:
    ff("-ss", str(cover_at or 1), "-i", out, "-frames:v", "1", "-q:v", "3", cover)
subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,duration",
                "-show_entries", "format=size", "-of", "compact", out])
