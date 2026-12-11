"""ショート版（縦 1080x1920・60秒以内）の組み立て。
使い方: python3 build/build_short.py <作業フォルダ> <ロングの作業フォルダ>
ロングの作業フォルダにある拡大済みの静止画（img/*.png, 3840x2160）から縦に切り出して使う。
流れ: 冒頭の一言 → 改札の別れ → 新幹線の窓から見た「好き」 → 俺もだよ → 本編への誘導
"""
import os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LONG = os.path.dirname(HERE)
AUD = os.path.join(LONG, "audio")
SH = os.path.join(AUD, "short")
WD = os.path.abspath(sys.argv[1]); os.makedirs(WD, exist_ok=True)
LIMG = os.path.join(os.path.abspath(sys.argv[2]), "img")
SR, FPS = 44100, 30
W, H = 1080, 1920
CW = 1215            # 3840x2160 から切り出す縦長の幅（2160 * 9/16）

def sh(cmd): subprocess.run(cmd, check=True)
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)

# ---------- セリフと間 ----------
# (音声, 字幕, 字幕の種類, 後ろの間)
SCRIPT = [
    (os.path.join(AUD, "01_s00_N.mp3"), "月に一度しか、\\N会えない恋だった", "N", 0.8),
    (os.path.join(SH, "41_mata_raigetsu_kuru.mp3"), "「また来月も来るね」", "T", 0.7),
    (os.path.join(SH, "42_un_wakatta.mp3"), "「うん。わかった」", "T", 0.6),
    (os.path.join(SH, "43_michi_konjau_1.mp3"), "「道混んじゃうから\\N行くね」", "T", 0.6),
    (os.path.join(SH, "44_un_mata_raigetsu_1.mp3"), "「うん。また来月」", "T", 1.8),
    (os.path.join(AUD, "45_s10_N.mp3"), None, "N", 0.9),
    (os.path.join(AUD, "46_s10_N.mp3"), None, "N", 0.0),   # 後ろの間は「好き」の長さで決める
    (os.path.join(SH, "47_oremo_dayo.mp3"), "「俺もだよ」", "T", 0.7),
    (os.path.join(AUD, "48_s10_N.mp3"), "当たり前だよ", "N", 1.2),
    (os.path.join(AUD, "49_s10_N.mp3"), None, "N", 1.0),
]
# 長いナレーションは文ごとに字幕を分ける（文字数で時間を按分）
SPLIT = {
    5: ["新幹線に乗るとき、僕はいつも", "彼女の車が見える側の\\N席に座っていた", "僕がどこにいるか\\N気づいていないだろうに", "彼女はいつも\\N手を振ってくれた"],
    6: ["今日も、そこにいた", "新幹線の中の僕には\\N聞こえないのに", "彼女の口が動くのが見えた"],
    9: ["でも、そんな好きな子に", "今日僕は\\N悲しい思いをさせた"],
}
SUKI = os.path.join(SH, "46b_suki.mp3")
INTRO = 0.8
lines = []; t = INTRO
for i, (src, text, kind, pause) in enumerate(SCRIPT):
    d = dur(src)
    if i == 6:
        pause = dur(SUKI) + 1.2
    lines.append({"src": src, "text": text, "kind": kind, "start": t, "dur": d})
    t += d + pause
END_CARD = t                 # ここから本編への誘導
END = END_CARD + 3.2
SUKI_T = lines[6]["start"] + lines[6]["dur"] + 0.5
def Ls(i): return lines[i]["start"]
def Le(i): return lines[i]["start"] + lines[i]["dur"]
def at_sub(i, k):
    parts = SPLIT[i]; n = [len(p.replace("\\N", "")) for p in parts]
    return Ls(i) + lines[i]["dur"] * sum(n[:k]) / sum(n)

# ---------- カット: (名前, 開始, 横の中心 0〜1, 動き) ----------
CUTS = [
    ("C01", 0.0, 0.48, "in"),
    ("C35", Ls(1) - 0.3, 0.72, "in"),
    ("C36", Ls(2) - 0.3, 0.42, "in"),
    ("C02", Ls(3) - 0.2, 0.60, "in"),
    ("C37", Ls(4) + 0.1, 0.58, "in"),
    ("C38", Le(4) + 0.4, 0.62, "out"),
    ("C39", Ls(5), 0.60, "in"),
    ("C40", at_sub(6, 1), 0.46, "movie"),
    ("C41", Ls(7) - 0.3, 0.60, "in"),
    ("C42", Ls(9) - 0.3, 0.53, "in"),
    ("C57", END_CARD - 0.2, 0.50, "out"),
]
starts = [c[1] for c in CUTS]
XF = 0.4
assert all(starts[i] + 1.0 < starts[i + 1] for i in range(len(starts) - 1)), starts
MOVIE = os.path.join(LONG, "movies", "C40_suki_B.mp4")

for i, (name, s, cx, mv) in enumerate(CUTS):
    a = 0.0 if i == 0 else s - XF / 2
    b = END if i == len(CUTS) - 1 else starts[i + 1] + XF / 2
    n = int(round((b - a) * FPS)); nn = max(n - 1, 1)
    out = os.path.join(WD, f"s{i:02d}.mp4")
    if mv == "movie":
        v0 = 0.2 - (SUKI_T + 0.3 - a); hold = max(0.0, -v0)
        x = int(3928 * cx - CW / 2)
        vf = (f"scale=3928:2160,crop={CW}:2160:{x}:0,fps={FPS},tpad=start_duration={hold:.3f}:start_mode=clone,"
              f"zoompan=z='1+0.05*on/{nn}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(v0, 0):.3f}", "-i", MOVIE, "-an", "-vf", vf,
            "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out])
    else:
        x = int(min(max(3840 * cx - CW / 2, 0), 3840 - CW))
        z = f"1+0.07*on/{nn}" if mv == "in" else f"1.07-0.07*on/{nn}"
        vf = (f"crop={CW}:2160:{x}:0,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
              f"format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(LIMG, name + ".png"), "-vf", vf,
            "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out])
    print(f"s{i:02d} {name} {b - a:5.2f}s", flush=True)

ins, fc, last = [], [], "0:v"
for i in range(len(CUTS)):
    ins += ["-i", os.path.join(WD, f"s{i:02d}.mp4")]
for i in range(len(CUTS) - 1):
    fc.append(f"[{last}][{i + 1}:v]xfade=transition=fade:duration={XF}:offset={starts[i + 1] - XF / 2:.3f}[x{i}]")
    last = f"x{i}"
fc.append(f"[{last}]fade=in:st=0:d=0.6,fade=out:st={END - 1.2:.3f}:d=1.2,format=yuv420p[v]")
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
    put(load(L["src"]), L["start"])
# 駅のざわめき（冒頭〜改札を抜けるまで）
st = load(os.path.join(SH, "se_station.mp3"))
k = 0.0; s_end = Ls(5) + 0.5
while k < s_end:
    seg = min(len(st) / SR, s_end + 1.0 - k)
    put(faded(st[:int(seg * SR)], 1.0, 1.0), k, 0.45); k += seg - 1.0
put(faded(load(os.path.join(SH, "se_gate.mp3")), 0.05, 0.8), Le(4) + 0.3, 0.6)
tr = load(os.path.join(SH, "se_train.mp3"))
tl = min(len(tr) / SR, END - Ls(5) + 0.5)
put(faded(tr[:int(tl * SR)], 1.5, 3.0), Ls(5) - 0.5, 0.38)
# 「俺もだよ」から、本編のエンディング曲の前奏を薄く
song = load(os.path.join(AUD, "bgm", "song_shizukana_ending.m4a"))
s0 = Ls(7) - 1.0; sl = min(END - s0, 16.0)
put(faded(song[:int(sl * SR)], 2.5, 2.0), s0, 0.22)
wav = os.path.join(WD, "mix.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", wav],
               input=np.clip(mix, -1, 1).tobytes(), check=True)

# ---------- 字幕（縦長用・下の操作ボタンを避けて少し上に） ----------
def ts(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
ev = []
for i, L in enumerate(lines):
    style = "Talk" if L["kind"] == "T" else "N"
    if i in SPLIT:
        parts = SPLIT[i]
        for k2, p in enumerate(parts):
            t0 = at_sub(i, k2); t1 = at_sub(i, k2 + 1) if k2 + 1 < len(parts) else Le(i) + 0.6
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},{style},,0,0,0,,{p}")
    else:
        ev.append(f"Dialogue: 0,{ts(L['start'])},{ts(Le(i) + 0.6)},{style},,0,0,0,,{L['text']}")
ev.append(f"Dialogue: 0,{ts(SUKI_T + 0.3)},{ts(SUKI_T + dur(SUKI) + 0.6)},Talk,,0,0,0,,「好き」")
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
Style: End,Noto Serif CJK JP,80,&H00FFFFFF,&H00FFFFFF,&H78000000,&H96000000,1,0,0,0,100,100,4,0,1,5,3,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

final = os.path.join(WD, "short_final.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-vf", f"subtitles={ass}", "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
    "-movflags", "+faststart", "-shortest", final])
light = os.path.join(LONG, "video", "short_1080x1920.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", final, "-c:v", "libx264", "-preset", "slow", "-b:v", "3500k",
    "-maxrate", "4500k", "-bufsize", "9000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", light])
print("END", round(END, 2), light)
