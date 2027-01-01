"""Turn edition.json into briefing.mp3, read by a natural-sounding voice (Kokoro, runs offline).

    python make_edition.py edition.json out_dir [voice]
Adds "minutes" to the JSON and writes out_dir/edition.json and out_dir/briefing.mp3.
Voices: am_michael (default), af_heart, af_bella, bf_emma, and others.
"""
import json, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
src, out = Path(sys.argv[1]), Path(sys.argv[2])
voice = sys.argv[3] if len(sys.argv) > 3 else "am_michael"
out.mkdir(parents=True, exist_ok=True)
mdir = Path.home() / ".kokoro"
mdir.mkdir(exist_ok=True)
for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
    if not (mdir / f).exists():
        urllib.request.urlretrieve(BASE + f, mdir / f)
k = Kokoro(str(mdir / "kokoro-v1.0.onnx"), str(mdir / "voices-v1.0.bin"))
lang = "en-gb" if voice.startswith("b") else "en-us"

d = json.loads(src.read_text())
parts = [d["intro"]]
for s in d["sections"]:
    parts.append(s["name"] + ".")
    for it in s["items"]:
        parts.append(" ".join(x for x in (it["h"] + ".", it["t"], it.get("w", "")) if x))
if d.get("todo"):
    parts.append(d["todo"])
if d.get("speak_actions") and d.get("actions"):
    words = "One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve".split()
    parts.append("Here is your to-do list for today.")
    parts += [f"{words[i] if i < len(words) else i + 1}. {a}" for i, a in enumerate(d["actions"])]
    parts.append("The list is on the briefing page, ready to copy into Loop.")
parts.append(d["outro"])

SAY = {".NET": "dot net", "MFA": "M F A", "e.g.": "for example"}
for a, b in SAY.items():
    parts = [p.replace(a, b) for p in parts]

audio, sr = [], 24000
for p in parts:
    samples, sr = k.create(p, voice=voice, speed=1.0, lang=lang)
    audio += [samples, np.zeros(int(sr * 0.7), dtype=samples.dtype)]
wav = out / "briefing.wav"
sf.write(wav, np.concatenate(audio), sr)
mp3 = out / "briefing.mp3"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "48k", str(mp3)], check=True)
wav.unlink()
secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                            capture_output=True, text=True, check=True).stdout)
d["minutes"] = max(1, round(secs / 60))
import time; d["v"] = str(int(time.time()))
(out / "edition.json").write_text(json.dumps(d, indent=1))
print(f"{sum(len(p.split()) for p in parts)} words, {secs/60:.1f} minutes -> {mp3}")
