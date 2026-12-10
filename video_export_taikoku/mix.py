"""ナレーション（vo/001.mp3...）と SE（se/*.mp3）を timing.json の時刻に置いて mix.wav を作る。
bgm.mp3 があれば、全編にループで敷き、声が出ている間は自動で下げる（ダッキング）。
使い方: python3 mix.py            → mix.wav（48kHz ステレオ、-14 LUFS）
        BGM_DB=-24 python3 mix.py → BGMの基本音量を変える（既定 -22dB）
"""
import json, subprocess, os
import numpy as np
SR = 48000
tm = json.load(open("timing.json")); T = tm["T"]; TOT = tm["TOTAL"]; N = len(T)
def load(f):
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, np.float32).copy()
n = int(TOT * SR) + SR
voice = np.zeros(n, np.float32); se = np.zeros(n, np.float32)
for i in range(N):
    a = load(f"vo/{i + 1:03d}.mp3"); s = int(T[i] * SR); voice[s:s + len(a)] += a[: n - s]
for name, t, vol in tm["SE"]:
    a = load(f"se/{name}.mp3") * vol; s = int(max(0, t) * SR)
    fade = min(len(a), int(0.3 * SR)); a[-fade:] *= np.linspace(1, 0, fade)
    se[s:s + len(a)] += a[: n - s]
mix = voice + se * 0.8
if os.path.exists("bgm.mp3"):
    b = load("bgm.mp3"); reps = int(np.ceil(n / len(b))); b = np.tile(b, reps)[:n]
    env = np.abs(voice); k = int(0.4 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    duck = 1 - 0.55 * np.clip(env / (env.max() * 0.08 + 1e-9), 0, 1)
    duck = np.convolve(duck, np.ones(k) / k, mode="same")
    g = 10 ** (float(os.environ.get("BGM_DB", -22)) / 20)
    fi = np.clip(np.arange(n) / (2 * SR), 0, 1) * np.clip((n - np.arange(n)) / (4 * SR), 0, 1)
    mix = mix + b * g * duck * fi
mix = mix[: int(TOT * SR)]
tmp = "mix_raw.f32"; mix.astype(np.float32).tofile(tmp)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp,
                "-af", "pan=stereo|c0=c0|c1=c0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000",
                "-c:a", "pcm_s16le", "mix.wav"], check=True)
os.remove(tmp); print("mix.wav", TOT)
