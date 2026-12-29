"""ショート版・始まりだけ（縦 1080x1920・60秒以内）。
使い方: python3 build/build_short6.py <作業フォルダ> <ロングの作業フォルダ>
出会いから告白までを明るく見せて、最後に「一緒にいられた季節は、長くなかった」「月に一度しか会えない恋だった」で落とす。
"""
import os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LONG = os.path.dirname(HERE)
AUD = os.path.join(LONG, "audio")
WD = os.path.abspath(sys.argv[1]); os.makedirs(WD, exist_ok=True)
LIMG = os.path.join(os.path.abspath(sys.argv[2]), "img")
SR, FPS = 44100, 30
W, H = 1080, 1920
CW = 1215            # 3840x2160 から切り出す縦長の幅
XF = 0.4             # 切り替えの重なり

def sh(cmd): subprocess.run(cmd, check=True)
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)
def A(n): return os.path.join(AUD, n)

GOLD, TALK = "{\\c&H5CCEFF&}", "{\\c&HFFFFFF&}"
S6 = os.path.join(AUD, "short6")
# (音声, 字幕の一覧, 種類 N/T, 後ろの間, この行の頭のカット, 字幕の途中で入れるカット {字幕番号: カット})
# カット = (名前, 横の中心, 動き in/out/movie, 動画の開始秒)
SEQ = [
    (A("05_s01_N.mp3"), ["出会ったのは、春だった"], "N", 0.5, ("C03", 0.75, "in", 0), {}),
    (A("10_s02_boku.mp3"), ["「なんで行かないの」"], "T", 0.3, ("C07", 0.72, "in", 0), {}),
    (A("11_s02_kanojo.mp3"), ["「一緒に行かないの？」"], "T", 0.7, ("C07", 0.30, "out", 0), {}),
    (os.path.join(S6, "n12_kizukeba.mp3"), ["けれど気づけば、\\N最後までふたりで隣に座って", "何気ない話をしていた"],
     "N", 0.7, ("C08", 0.30, "in", 0), {}),
    (A("14_s03_boku.mp3"), ["「今度ふたりで\\N行かない？」"], "T", 0.3, ("C10", 0.68, "in", 0), {}),
    (A("15_s03_kanojo.mp3"), ["「行きたい」"], "T", 0.8, ("C10", 0.30, "out", 0), {}),
    (A("17_s03_kanojo.mp3"), ["「私、そんなに\\N高いものじゃなくても\\Nいいからね」"], "T", 0.6, ("C12", 0.25, "in", 0), {}),
    (os.path.join(S6, "n18_keigo.mp3"), ["いつの間にか、\\N彼女の言葉から\\N敬語が消えていた"], "N", 0.7, ("C13", 0.45, "in", 0), {}),
    (A("20_s04_N.mp3"), ["その笑顔が、\\Nかわいくて仕方がなかった", "だから、自然と\\N気持ちを伝えた"],
     "N", 0.6, ("C16", 0.28, "in", 0), {1: ("C16", 0.86, "out", 0)}),
    (A("22_s04_N.mp3"), ["彼女は涙を浮かべて、\\N僕の腕の中に入ってきた"], "N", 0.3, ("C17", 0.50, "in", 0), {}),
    (A("23_s04_kanojo.mp3"), ["「私も、ずっと\\Nそう思ってた」"], "T", 1.2, None, {}),
    (os.path.join(S6, "n25_nagakunakatta.mp3"), ["一緒にいられた季節は、\\N長くなかった"], "N", 0.8, ("C18", 0.50, "in", 0), {}),
    (A("01_s00_N.mp3"), [f"{GOLD}月に一度{TALK}しか\\N会えない恋だった"], "N", 1.0, ("C39", 0.60, "in", 0), {}),
]
INTRO = 0.5
lines = []; t = INTRO
for src, subs, kind, pause, cut, mid in SEQ:
    d = src[1] if isinstance(src, tuple) else dur(src)
    lines.append({"src": src, "subs": subs, "kind": kind, "start": t, "dur": d, "cut": cut, "mid": mid})
    t += d + pause
END_CARD = t
END = END_CARD + 3.4

def sub_times(L):
    n = [len(re.sub(r"\{[^}]*\}", "", s).replace("\\N", "")) for s in L["subs"]]
    return [L["start"] + L["dur"] * sum(n[:k]) / sum(n) for k in range(len(n) + 1)]

CUTS = []
for i, L in enumerate(lines):
    if L["cut"]:
        s = 0.0 if i == 0 else L["start"] - 0.2
        CUTS.append((s,) + L["cut"])
    tt = sub_times(L) if L["subs"] else []
    for k, c in L["mid"].items():
        CUTS.append((tt[k] - 0.15,) + c)
CUTS.append((END_CARD - 0.2, "C01", 0.50, "in", 0))
CUTS.sort(key=lambda c: c[0])
starts = [c[0] for c in CUTS]
assert all(starts[i] + 1.0 < starts[i + 1] for i in range(len(starts) - 1)), [(c[1], round(c[0], 2)) for c in CUTS]

for i, (s, name, cx, mv, vo) in enumerate(CUTS):
    a = 0.0 if i == 0 else s - XF / 2
    b = END if i == len(CUTS) - 1 else starts[i + 1] + XF / 2
    n = int(round((b - a) * FPS)); nn = max(n - 1, 1)
    out = os.path.join(WD, f"s{i:02d}.mp4")
    if mv == "movie":
        # Grokの動画（1248x704）を高さ2160に合わせて縦に切り出す。足りない分は最後の絵で止める
        x = int(min(max(3829 * cx - CW / 2, 0), 3829 - CW))
        vf = (f"scale=3829:2160,crop={CW}:2160:{x}:0,fps={FPS},tpad=stop_duration=20:stop_mode=clone,"
              f"zoompan=z='1+0.04*on/{nn}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{vo:.3f}", "-i", os.path.join(LONG, "movies", name + "_grok.mp4"),
            "-an", "-vf", vf, "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out])
    else:
        x = int(min(max(3840 * cx - CW / 2, 0), 3840 - CW))
        z = f"1+0.07*on/{nn}" if mv == "in" else f"1.07-0.07*on/{nn}"
        vf = (f"crop={CW}:2160:{x}:0,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
              f"format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(LIMG, name + ".png"), "-vf", vf,
            "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out])
    print(f"s{i:02d} {name} {a:6.2f}-{b:6.2f}", flush=True)

ins, fc, last = [], [], "0:v"
for i in range(len(CUTS)):
    ins += ["-i", os.path.join(WD, f"s{i:02d}.mp4")]
for i in range(len(CUTS) - 1):
    fc.append(f"[{last}][{i + 1}:v]xfade=transition=fade:duration={XF}:offset={starts[i + 1] - XF / 2:.3f}[x{i}]")
    last = f"x{i}"
fc.append(f"[{last}]fade=in:st=0:d=0.5,fade=out:st={END - 1.2:.3f}:d=1.2,format=yuv420p[v]")
vid = os.path.join(WD, "video.mp4")
sh(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-r", str(FPS), vid])

# ---------- 音声 ----------
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()
def faded(x, fi, fo):
    y = x.copy(); a = max(int(fi * SR), 1); b = max(int(fo * SR), 1)
    y[:a] *= np.linspace(0, 1, a); y[-b:] *= np.linspace(1, 0, b); return y
mix = np.zeros(int((END + 1) * SR), dtype=np.float32)
def put(x, t0, g=1.0):
    i = int(t0 * SR); mix[i:i + len(x)] += x[:len(mix) - i] * g
for L in lines:
    if not isinstance(L["src"], tuple):
        put(load(L["src"]), L["start"])
def Ls(i): return lines[i]["start"]
def Le(i): return lines[i]["start"] + lines[i]["dur"]
def bed(path, t0, t1, g):
    x = load(path); n = int((t1 - t0) * SR); x = np.tile(x, n // len(x) + 1)[:n]
    put(faded(x, 0.8, 1.2), t0, g)
bed(os.path.join(AUD, "sfx", "office.mp3"), 0.0, Le(2) + 0.4, 0.22)
bed(os.path.join(AUD, "sfx", "restaurant.mp3"), Ls(3) - 0.3, Le(3) + 0.5, 0.25)
bed(os.path.join(AUD, "se_park.mp3"), Ls(8) - 0.3, Le(11) + 0.6, 0.28)
# 音楽：明るいインスト曲Aで始まり、「長くなかった」からエンディング曲の前奏に変わる
music = np.zeros_like(mix)
b = load(os.path.join(AUD, "bgm", "inst_A.m4a"))[:int((Ls(11) + 0.2) * SR)]
music[:len(b)] += faded(b, 1.5, 1.2) * 0.20
song = load(os.path.join(AUD, "bgm", "song_shizukana_ending.m4a"))[:int(min(END - Ls(11) + 0.5, 16.2) * SR)]
i0 = int((Ls(11) - 0.3) * SR); music[i0:i0 + len(song)] += faded(song, 1.0, 2.0)[:len(music) - i0] * 0.24
speech = np.zeros(len(mix), dtype=np.float32)
for L in lines:
    if not isinstance(L["src"], tuple):
        speech[int((L["start"] - 0.2) * SR):int((L["start"] + L["dur"] + 0.2) * SR)] = 1.0
k = int(0.4 * SR); cs = np.concatenate([[0.0], np.cumsum(speech, dtype=np.float64)]); idx = np.arange(len(speech))
speech = ((cs[np.minimum(idx + k // 2, len(speech))] - cs[np.maximum(idx - k // 2, 0)]) / k).astype(np.float32)
mix += music * (1.0 - 0.5 * speech)
wav = os.path.join(WD, "mix.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", wav],
               input=np.clip(mix, -1, 1).tobytes(), check=True)

# ---------- 字幕 ----------
def ts(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
ev = []
for i, L in enumerate(lines):
    if not L["subs"]: continue
    style = {"T": "Talk", "N": "N"}[L["kind"]]
    tt = sub_times(L)
    for k2, s in enumerate(L["subs"]):
        t1 = tt[k2 + 1] if k2 + 1 < len(L["subs"]) else min(Le(i) + 0.6, lines[i + 1]["start"] if i + 1 < len(lines) else END)
        ev.append(f"Dialogue: 0,{ts(tt[k2])},{ts(t1)},{style},,0,0,0,,{s}")
ev.append(f"Dialogue: 1,{ts(0.3)},{ts(Le(2) + 0.5)},Hook,,0,0,0,,始まりは、\\N{{\\c&H5CCEFF&}}彼女のひと言だった")
ev.append(f"Dialogue: 0,{ts(END_CARD + 0.3)},{ts(END)},End,,0,0,0,,この恋の\\N続きと終わりは\\N{{\\c&H5CCEFF&}}本編で")
ass = os.path.join(WD, "subs.ass")
open(ass, "w", encoding="utf-8").write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: N,Noto Serif CJK JP,66,&H00FFFFFF,&H00FFFFFF,&H64000000,&H96000000,0,0,0,0,100,100,2,0,1,4,2,2,70,70,520,1
Style: Talk,Noto Serif CJK JP,72,&H00E6F4FF,&H00FFFFFF,&H64000000,&H96000000,1,0,0,0,100,100,2,0,1,4,2,2,70,70,520,1
Style: Hook,Noto Serif CJK JP,84,&H00FFFFFF,&H00FFFFFF,&H78000000,&H96000000,1,0,0,0,100,100,4,0,1,5,3,8,60,60,300,1
Style: Tag,Noto Serif CJK JP,56,&H00FFFFFF,&H00FFFFFF,&H78000000,&H96000000,1,0,0,0,100,100,3,0,1,4,2,8,60,60,330,1
Style: End,Noto Serif CJK JP,80,&H00FFFFFF,&H00FFFFFF,&H78000000,&H96000000,1,0,0,0,100,100,4,0,1,5,3,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

final = os.path.join(WD, "short_final.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-vf", f"subtitles={ass}", "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
    "-movflags", "+faststart", "-shortest", final])
light = os.path.join(LONG, "video", "short6_hajimari_1080x1920.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", final, "-c:v", "libx264", "-preset", "slow", "-b:v", "3500k",
    "-maxrate", "4500k", "-bufsize", "9000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", light])
print("END", round(END, 2), light)
