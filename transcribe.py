# usage: venv-whisper/bin/python transcribe.py files...   (checks audio for speech; used to vet SFX/music/generated-clip audio)
import sys, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("base", device="cpu", compute_type="int8")
for f in sys.argv[1:]:
    raw = subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-i",f,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32)
    segs, info = m.transcribe(a, language="en")
    txt = " | ".join(f"[{s.start:.1f}-{s.end:.1f}] {s.text.strip()} (nospeech={s.no_speech_prob:.2f})" for s in segs)
    print(f, "=>", txt or "(no speech)")
