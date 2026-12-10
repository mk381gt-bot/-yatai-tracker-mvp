import json, subprocess, sys, re
import numpy as np
SR = 48000; S = sys.argv[1]; START = float(sys.argv[2])
tm = json.load(open(f"{S}_timing.json")); T = tm["T"]; TOT = tm["TOTAL"]; n = int(TOT * SR)
def load(f, ch=1, ss=None, t=None):
    a = ["ffmpeg", "-loglevel", "error"] + (["-ss", str(ss), "-t", str(t)] if ss is not None else []) + ["-i", f, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"]
    x = np.frombuffer(subprocess.check_output(a), np.float32).copy()
    return x.reshape(-1, ch) if ch > 1 else x
def lufs(x):
    x = x if x.ndim == 2 else np.stack([x, x], 1)
    p = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr.decode())[-1])
voice = np.zeros(n + SR, np.float32); se = np.zeros(n + SR, np.float32)
for i in range(len(T)):
    a = load(f"vo_{S}/{i + 1:02d}.mp3"); s = int(T[i] * SR); voice[s:s + len(a)] += a
for name, t, vol in tm["SE"]:
    a = load(f"../se/{name}.mp3") * vol; s = int(max(0, t) * SR); f = min(len(a), int(0.3 * SR)); a[-f:] *= np.linspace(1, 0, f)
    se[s:s + len(a)] += a[: len(se) - s]
voice, se = voice[:n], se[:n]
b = load("../bgm.mp3", 2, START, TOT)[:n]
b = np.pad(b, ((0, n - len(b)), (0, 0)))
g = 10 ** ((lufs(voice) - 12 - lufs(b)) / 20)
env = np.convolve(np.abs(voice), np.ones(int(0.3 * SR)) / int(0.3 * SR), mode="same")
talk = np.clip(env / (np.percentile(env[env > 0], 50) * 0.5 + 1e-9), 0, 1)
talk = np.convolve(talk, np.ones(int(0.6 * SR)) / int(0.6 * SR), mode="same")
fade = np.clip(np.arange(n) / (0.8 * SR), 0, 1) * np.clip((n - np.arange(n)) / (2.0 * SR), 0, 1)
mix = np.stack([voice + se * 0.8] * 2, 1) + b * (g * 10 ** (-7 * talk / 20) * fade)[:, None]
mix.astype(np.float32).tofile("tmp.f32")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "tmp.f32", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "pcm_s16le", f"{S}_mix.wav"], check=True)
print(S, "mixed", TOT)
