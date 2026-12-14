"""ショート版・彼女の視点（縦 1080x1920・60秒以内）。
使い方: python3 build/build_short3.py <作業フォルダ> <ロングの作業フォルダ>
彼女のモノローグで、会いに来てくれた日々→強い言葉→優しすぎた彼→改札→どの窓か分からないまま
「好き」と言う→彼が窓の向こうで何と答えたのか、私は知らない。
"""
import os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LONG = os.path.dirname(HERE)
AUD = os.path.join(LONG, "audio")
SH = os.path.join(AUD, "short")
S3 = os.path.join(AUD, "short3")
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

SUKI = os.path.join(SH, "46b_suki.mp3")
# (音声 or "SUKI", 字幕の一覧, 種類 N/T, 後ろの間, この行の頭で切り替えるカット (名前, 横の中心, 動き) or None)
SEQ = [
    (os.path.join(S3, "w1_mado.mp3"), ["新幹線の、どの窓に\\N彼がいるのか", "私には、分からなかった"], "W", 0.7, ("C39", 0.60, "in")),
    (os.path.join(S3, "w2_tsuki.mp3"), ["月に一度、彼は東京から", "会いに来てくれた"], "W", 0.6, ("C23", 0.24, "in")),
    (os.path.join(S3, "w4_kakushiteru.mp3"), ["何か、隠してる", "そう思ったら、\\N強い言葉が返ってきた"], "W", 0.4, ("C32", 0.0, "pan")),
    (os.path.join(S3, "w5_hanarete.mp3"), ["少しだけ、\\N離れて歩いた"], "W", 0.6, ("C33", 0.50, "in")),
    (os.path.join(S3, "w6_yasashikatta.mp3"), ["そのあと彼は、\\Nいつもよりずっと優しかった", "だから、余計に分かった"], "W", 0.8, ("C34", 0.30, "in")),
    (os.path.join(SH, "41_mata_raigetsu_kuru.mp3"), ["「また来月も来るね」"], "T", 0.6, ("C35", 0.72, "in")),
    (os.path.join(SH, "43_michi_konjau_1.mp3"), ["「道混んじゃうから\\N行くね」"], "T", 0.6, ("C36", 0.42, "in")),
    (os.path.join(S3, "w7_nakisou.mp3"), ["泣きそうな顔は、\\N見せたくなかった"], "W", 0.8, ("C02", 0.36, "in")),
    (os.path.join(S3, "w8_tewofutta.mp3"), ["どの窓か分からないまま、\\N手を振った"], "W", 0.3, ("C40", 0.46, "movie")),
    ("SUKI", ["「好き」"], "T", 0.9, None),
    ("GHOST", ["（俺もだよ）"], "G", 0.4, ("C41", 0.60, "in")),
    (os.path.join(S3, "w9_shiranai.mp3"), ["彼が窓の向こうで、\\N何て答えたのか", "私は、知らない"], "W", 0.9, None),
]
EXTRA_CUTS = []      # 行の途中で入れるカット (時刻を後で決める)
INTRO = 0.5
lines = []; t = INTRO
for src, subs, kind, pause, cut in SEQ:
    d = dur(SUKI) if src == "SUKI" else (1.8 if src == "GHOST" else dur(src))   # 彼女の視点では「好き」を声で
    lines.append({"src": src, "subs": subs, "kind": kind, "start": t, "dur": d, "cut": cut})
    t += d + pause
END_CARD = t
END = END_CARD + 3.2

def sub_times(L):
    n = [len(s.replace("\\N", "")) for s in L["subs"]]
    return [L["start"] + L["dur"] * sum(n[:k]) / sum(n) for k in range(len(n) + 1)]

CUTS = []
for i, L in enumerate(lines):
    if L["cut"]:
        name, cx, mv = L["cut"]
        s = 0.0 if i == 0 else L["start"] - 0.2
        CUTS.append((name, s, cx, mv))
CUTS.append(("C57", END_CARD - 0.2, 0.50, "out"))
starts = [c[1] for c in CUTS]
assert all(starts[i] + 1.0 < starts[i + 1] for i in range(len(starts) - 1)), [(c[0], round(c[1], 2)) for c in CUTS]
MOVIE = os.path.join(LONG, "movies", "C40_suki_B.mp4")
SUKI_LINE = [L for L in lines if L["src"] == "SUKI"][0]

for i, (name, s, cx, mv) in enumerate(CUTS):
    a = 0.0 if i == 0 else s - XF / 2
    b = END if i == len(CUTS) - 1 else starts[i + 1] + XF / 2
    n = int(round((b - a) * FPS)); nn = max(n - 1, 1)
    out = os.path.join(WD, f"s{i:02d}.mp4")
    if mv == "movie":
        # 動画の0.2秒（大きく口が開き始める）を字幕の出だしに合わせる
        v0 = 0.2 - (SUKI_LINE["start"] + 0.28 - a); hold = max(0.0, -v0)
        x = int(3928 * cx - CW / 2)
        vf = (f"scale=3928:2160,crop={CW}:2160:{x}:0,fps={FPS},tpad=start_duration={hold:.3f}:start_mode=clone,"
              f"zoompan=z='1+0.05*on/{nn}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(v0, 0):.3f}", "-i", MOVIE, "-an", "-vf", vf,
            "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out])
    elif mv == "pan":
        # 彼女（左）から、強く言い返す彼（右）へゆっくり横に流す
        x0, x1 = 3840 * 0.20 - CW / 2, 3840 * 0.80 - CW / 2
        x0 = min(max(x0, 0), 3840 - CW); x1 = min(max(x1, 0), 3840 - CW)
        T = max((b - a) - 1.6, 0.5)
        vf = (f"crop={CW}:2160:'{x0:.0f}+({x1 - x0:.0f})*clip((t-0.8)/{T:.2f},0,1)':0,scale={W}:{H},format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(LIMG, name + ".png"),
            "-vf", vf, "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out])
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
    if L["src"] == "SUKI":
        put(load(SUKI), L["start"])
    elif L["src"] != "GHOST":
        put(load(L["src"]), L["start"])
def Ls(i): return lines[i]["start"]
def Le(i): return lines[i]["start"] + lines[i]["dur"]
# 改札のざわめき → 駐車場では新幹線が出ていく音
st = load(os.path.join(SH, "se_station.mp3"))
put(faded(st[:int((Le(7) - Ls(5) + 1.5) * SR)], 0.8, 1.2), Ls(5) - 0.5, 0.40)
tr = load(os.path.join(SH, "se_train.mp3"))
tl = min(len(tr) / SR, END - Ls(8) + 0.5)
put(faded(tr[:int(tl * SR)], 1.5, 2.5), Ls(8) - 0.5, 0.30)
# 音楽：前半は本編の明るめのインスト曲A、駐車場からエンディング曲の前奏（歌い出し前まで）
music = np.zeros_like(mix)
b = load(os.path.join(AUD, "bgm", "inst_A.m4a"))[:int((Ls(5) + 0.3) * SR)]
music[:len(b)] += faded(b, 1.5, 2.0) * 0.20
song = load(os.path.join(AUD, "bgm", "song_shizukana_ending.m4a"))[:int(min(END - Ls(8) + 0.5, 16.2) * SR)]
i0 = int((Ls(8) - 0.5) * SR); music[i0:i0 + len(song)] += faded(song, 2.0, 2.0)[:len(music) - i0] * 0.24
speech = np.zeros(len(mix), dtype=np.float32)
for L in lines:
    if L["src"] != "GHOST":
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
    style = {"T": "Talk", "W": "N", "G": "Ghost"}[L["kind"]]
    tt = sub_times(L)
    for k2, s in enumerate(L["subs"]):
        t1 = tt[k2 + 1] if k2 + 1 < len(L["subs"]) else min(Le(i) + 0.6, lines[i + 1]["start"] if i + 1 < len(lines) else END)
        ev.append(f"Dialogue: 0,{ts(tt[k2])},{ts(t1)},{style},,0,0,0,,{s}")
ev.append(f"Dialogue: 1,{ts(0.3)},{ts(Le(0) + 0.4)},Hook,,0,0,0,,聞こえないと知っていて\\N{{\\c&H5CCEFF&}}それでも言った言葉")
ev.append(f"Dialogue: 0,{ts(END_CARD + 0.3)},{ts(END)},End,,0,0,0,,彼の側の物語と\\N彼女の“その後”は\\N{{\\c&H5CCEFF&}}本編で")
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
Style: Ghost,Noto Serif CJK JP,64,&H00B4B4B4,&H00FFFFFF,&H96000000,&H96000000,0,1,0,0,100,100,2,0,1,3,1,2,70,70,520,1
Style: Hook,Noto Serif CJK JP,84,&H00FFFFFF,&H00FFFFFF,&H78000000,&H96000000,1,0,0,0,100,100,4,0,1,5,3,8,60,60,300,1
Style: End,Noto Serif CJK JP,80,&H00FFFFFF,&H00FFFFFF,&H78000000,&H96000000,1,0,0,0,100,100,4,0,1,5,3,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

final = os.path.join(WD, "short_final.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-vf", f"subtitles={ass}", "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
    "-movflags", "+faststart", "-shortest", final])
light = os.path.join(LONG, "video", "short3_her_1080x1920.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", final, "-c:v", "libx264", "-preset", "slow", "-b:v", "3500k",
    "-maxrate", "4500k", "-bufsize", "9000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", light])
print("END", round(END, 2), light)
