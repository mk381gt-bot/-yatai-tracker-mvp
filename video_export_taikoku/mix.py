"""ナレーション（vo/001.mp3...）と SE（se/*.mp3）を timing.json の時刻に置いて mix.wav を作る。
bgm.mp3 があれば全編に敷く（ステレオのまま）。声の大きさを測り、BGMは声より BGM_GAP dB 小さくそろえ、
声が出ている間はさらに DUCK_DB 下げる（ダッキング）。最後に全体を -14 LUFS に。
使い方: python3 mix.py                     → mix.wav（48kHz ステレオ）
        BGM_GAP=14 DUCK_DB=8 python3 mix.py → 既定値（BGMは声より14dB小さく、声の間はさらに8dB下げる）
"""
import json, subprocess, os, re
import numpy as np
SR = 48000
tm = json.load(open("timing.json")); T = tm["T"]; TOT = tm["TOTAL"]; N = len(T)
def load(f, ch=1):
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"])
    a = np.frombuffer(raw, np.float32).copy()
    return a.reshape(-1, ch) if ch > 1 else a
def lufs(x):
    x = x if x.ndim == 2 else np.stack([x, x], 1)
    p = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr.decode()); return float(m[-1])
n = int(TOT * SR) + SR
voice = np.zeros(n, np.float32); se = np.zeros(n, np.float32)
for i in range(N):
    a = load(f"vo/{i + 1:03d}.mp3"); s = int(T[i] * SR); voice[s:s + len(a)] += a[: n - s]
for name, t, vol in tm["SE"]:
    a = load(f"se/{name}.mp3") * vol; s = int(max(0, t) * SR)
    fade = min(len(a), int(0.3 * SR)); a[-fade:] *= np.linspace(1, 0, fade)
    se[s:s + len(a)] += a[: n - s]
mix = np.stack([voice + se * 0.8] * 2, 1)
if os.path.exists("bgm.mp3"):
    b = load("bgm.mp3", 2)
    if len(b) < n: b = np.concatenate([b] * int(np.ceil(n / len(b))))[:n]
    b = b[:n]
    lv, lb = lufs(voice[: int(TOT * SR)]), lufs(b[: int(TOT * SR)])
    gap = float(os.environ.get("BGM_GAP", 14)); duck_db = float(os.environ.get("DUCK_DB", 8))
    g = 10 ** ((lv - gap - lb) / 20)
    env = np.abs(voice); k = int(0.3 * SR); env = np.convolve(env, np.ones(k) / k, mode="same")
    talk = np.clip(env / (np.percentile(env[env > 0], 50) * 0.5 + 1e-9), 0, 1)
    k2 = int(0.6 * SR); talk = np.convolve(talk, np.ones(k2) / k2, mode="same")
    duck = 10 ** (-duck_db * talk / 20)
    mix = mix + b * (g * duck)[:, None]
    print(f"voice {lv:.1f} LUFS, bgm {lb:.1f} LUFS -> gain {20 * np.log10(g):+.1f} dB, duck -{duck_db} dB while speaking")
mix = mix[: int(TOT * SR)]
tmp = "mix_raw.f32"; mix.astype(np.float32).tofile(tmp)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", tmp,
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000",
                "-c:a", "pcm_s16le", "mix.wav"], check=True)
os.remove(tmp); print("mix.wav", TOT)
