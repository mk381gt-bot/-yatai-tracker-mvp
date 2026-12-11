"""ショート版・拳の意味を追う版（縦 1080x1920・60秒以内）。
使い方: python3 build/build_short2.py <作業フォルダ> <ロングの作業フォルダ>
帰りの新幹線で握りしめた拳から始めて、窓越しの「好き」→ほどけない手→言えなかった会社のこと
→ぶつけてしまったいらだち→それでも見送ってくれた彼女→拳に戻って「自分への怒り」と明かす。
"""
import os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LONG = os.path.dirname(HERE)
AUD = os.path.join(LONG, "audio")
SH = os.path.join(AUD, "short")
S2 = os.path.join(AUD, "short2")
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
    (os.path.join(S2, "n1_kobushi.mp3"), ["帰りの新幹線で、僕は", "膝の上の拳を\\N握りしめていた"], "N", 0.6, ("C42", 0.53, "in")),
    (os.path.join(S2, "n2_mado.mp3"), ["窓の外で、\\N彼女が手を振っていた"], "N", 0.2, ("C39", 0.60, "in")),
    ("SUKI", ["「好き」"], "T", 0.5, ("C40", 0.46, "movie")),
    (os.path.join(SH, "47_oremo_dayo.mp3"), ["「俺もだよ」"], "T", 0.7, ("C41", 0.60, "in")),
    (os.path.join(S2, "n3_hodokenai_trim.mp3"), ["笑って返したのに", "この手だけは、\\Nほどけなかった"], "N", 0.9, ("C42", 0.50, "out")),
    (os.path.join(S2, "n4_kaisha.mp3"), ["会社が傾いていることを", "僕は、彼女に\\N言えずにいた"], "N", 0.5, ("C30", 0.38, "in")),
    (os.path.join(S2, "n5_iradachi.mp3"), ["そのいらだちを、\\N彼女にぶつけてしまった"], "N", 2.0, ("C32", 0.0, "pan")),
    (os.path.join(S2, "n6_miokuri.mp3"), ["それでも彼女は、いつものように", "改札まで\\N見送ってくれた"], "N", 0.4, ("C36", 0.42, "in")),
    (os.path.join(SH, "41_mata_raigetsu_kuru.mp3"), ["「また来月も来るね」"], "T", 0.9, ("C35", 0.72, "in")),
    (os.path.join(AUD, "49_s10_N.mp3"), ["でも、そんな好きな子に", "今日僕は\\N悲しい思いをさせた"], "N", 0.7, ("C42", 0.53, "in")),
    (os.path.join(S2, "n7_ikari.mp3"), ["握りしめていたのは", "自分への、怒りだった"], "N", 0.8, None),
]
EXTRA_CUTS = []      # 行の途中で入れるカット (時刻を後で決める)
INTRO = 0.5
lines = []; t = INTRO
for src, subs, kind, pause, cut in SEQ:
    d = 1.9 if src == "SUKI" else dur(src)     # 「好き」は声なし。口の動きぶんの長さ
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
    if i == 6:   # ぶつけてしまった → 先を歩く彼女の後ろ姿
        CUTS.append(("C33", L["start"] + L["dur"] + 0.3, 0.50, "in"))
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
        v0 = 0.2 - (SUKI_LINE["start"] - a); hold = max(0.0, -v0)
        x = int(3928 * cx - CW / 2)
        vf = (f"scale=3928:2160,crop={CW}:2160:{x}:0,fps={FPS},tpad=start_duration={hold:.3f}:start_mode=clone,"
              f"zoompan=z='1+0.05*on/{nn}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(v0, 0):.3f}", "-i", MOVIE, "-an", "-vf", vf,
            "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out])
    elif mv == "pan":
        # 言い返す男（右）から、言葉を失う女（左）へゆっくり横に流す
        x0, x1 = 3840 * 0.80 - CW / 2, 3840 * 0.20 - CW / 2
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
    if L["src"] != "SUKI":
        put(load(L["src"]), L["start"])
def Ls(i): return lines[i]["start"]
def Le(i): return lines[i]["start"] + lines[i]["dur"]
# 新幹線の走行音（車内の場面）
tr = load(os.path.join(SH, "se_train.mp3"))
def train(t0, t1, g):
    x = tr
    while len(x) / SR < t1 - t0:
        o = SR; x = np.concatenate([x[:-o], x[-o:] * np.linspace(1, 0, o) + x[:o] * np.linspace(0, 1, o), x[o:]])
    put(faded(x[:int((t1 - t0) * SR)], 1.0, 1.2), t0, g)
train(0.0, Le(4) + 0.8, 0.30)
# 回想：職場・歩道は静かに、改札は駅のざわめき
put(faded(load(os.path.join(AUD, "sfx", "office.mp3"))[:int((Le(5) - Ls(5) + 1.0) * SR)], 0.6, 0.8), Ls(5) - 0.3, 0.16)
st = load(os.path.join(SH, "se_station.mp3"))
put(faded(st[:int((Le(8) - Ls(7) + 1.5) * SR)], 0.8, 1.0), Ls(7) - 0.4, 0.40)
train(Ls(9) - 0.4, END, 0.28)
# 音楽：本編のインスト曲B（低くゆっくり）を全体に薄く、最後はエンディング曲の前奏
music = np.zeros_like(mix)
b = load(os.path.join(AUD, "bgm", "inst_B.m4a"))[:int((Ls(9) + 0.5) * SR)]
music[:len(b)] += faded(b, 1.5, 2.0) * 0.20
song = load(os.path.join(AUD, "bgm", "song_shizukana_ending.m4a"))[:int((END - Ls(9) + 0.5) * SR)]
i0 = int((Ls(9) - 0.5) * SR); music[i0:i0 + len(song)] += faded(song, 2.0, 1.5)[:len(music) - i0] * 0.24
speech = np.zeros(len(mix), dtype=np.float32)
for L in lines:
    if L["src"] != "SUKI":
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
    style = "Talk" if L["kind"] == "T" else "N"
    tt = sub_times(L)
    for k2, s in enumerate(L["subs"]):
        t1 = tt[k2 + 1] if k2 + 1 < len(L["subs"]) else min(Le(i) + 0.6, lines[i + 1]["start"] if i + 1 < len(lines) else END)
        ev.append(f"Dialogue: 0,{ts(tt[k2])},{ts(t1)},{style},,0,0,0,,{s}")
ev.append(f"Dialogue: 1,{ts(0.3)},{ts(Le(0) + 0.4)},Hook,,0,0,0,,この手は、\\N{{\\c&H5CCEFF&}}何を握りしめていたのか")
ev.append(f"Dialogue: 0,{ts(END_CARD + 0.3)},{ts(END)},End,,0,0,0,,この恋の始まりと\\N彼女の“その後”は\\N{{\\c&H5CCEFF&}}本編で")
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
Style: End,Noto Serif CJK JP,80,&H00FFFFFF,&H00FFFFFF,&H78000000,&H96000000,1,0,0,0,100,100,4,0,1,5,3,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

final = os.path.join(WD, "short_final.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-vf", f"subtitles={ass}", "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
    "-movflags", "+faststart", "-shortest", final])
light = os.path.join(LONG, "video", "short2_1080x1920.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", final, "-c:v", "libx264", "-preset", "slow", "-b:v", "3500k",
    "-maxrate", "4500k", "-bufsize", "9000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", light])
print("END", round(END, 2), light)
