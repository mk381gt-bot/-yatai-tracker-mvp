"""ロング版の組み立て。
使い方: python3 build/build_long.py <作業フォルダ>
long/images の静止画61枚と long/audio の音声81本＋環境音から、
字幕入り・ゆっくり寄り引きする 1920x1080 の動画を作る。
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
LONG = os.path.dirname(HERE)
IMG = os.path.join(LONG, "images")
AUD = os.path.join(LONG, "audio")
WD = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "work")
os.makedirs(WD, exist_ok=True)
SR = 44100
FPS = 30

def sh(cmd):
    subprocess.run(cmd, check=True)

def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", p], capture_output=True, text=True).stdout)

# ---------- 台本（字幕の文字と間） ----------
ROLE = {"N": "N", "僕": "boku", "彼女": "kanojo", "部長": "bucho", "上司": "joshi", "子供": "kodomo", "旦那": "danna"}
script = []
for ln in open(os.path.join(LONG, "SCRIPT_long.md"), encoding="utf-8"):
    m = re.match(r"^(N|僕|彼女|部長|上司|子供|旦那): (.*?) \[(.*)\]\s*$", ln)
    if not m:
        continue
    who, text, br = m.groups()
    pause = float(re.findall(r"[\d.]+", br)[-1])
    script.append((ROLE[who], text.strip("「」"), pause))
manifest = json.load(open(os.path.join(AUD, "manifest.json"), encoding="utf-8"))
assert len(script) == len(manifest) == 81

# ---------- 時間割 ----------
INTRO = 2.5          # 改札の環境音だけが鳴る時間
TAIL = 2.0           # 最後の間のあとに残す余韻
# 改札〜発車はショート版の音声をそのまま使う
SH = os.path.join(AUD, "short")
SHORT_VOICE = {"41": os.path.join(SH, "41_mata_raigetsu_kuru.mp3"), "42": os.path.join(SH, "42_un_wakatta.mp3"),
               "43": os.path.join(SH, "43_michi_konjau_1.mp3"), "44": os.path.join(SH, "44_un_mata_raigetsu_1.mp3"),
               "47": os.path.join(SH, "47_oremo_dayo.mp3")}
SUKI = os.path.join(SH, "46b_suki.mp3")
lines = []
t = INTRO
for (role, text, pause), mf in zip(script, manifest):
    assert mf["id"].endswith(role)
    src = SHORT_VOICE.get(mf["id"][:2], os.path.join(AUD, mf["id"] + ".mp3"))
    d = dur(src)
    if mf["id"][:2] == "46":   # 口が「好き」と動く無音に、ショートの「好き」を入れる
        pause = max(pause, dur(SUKI) + 1.2)
    lines.append({"id": mf["id"], "role": role, "text": text, "start": t, "dur": d, "pause": pause, "src": src})
    t += d + pause
END = t + TAIL
# エンディング曲「静かなエンディング」は、反対側の席に座って帰る場面（70行目）から始める。
# 2番の「昨日の痛みは遠く流れる」（曲の87.2秒）を歌い切るところまで映像を延ばす
SONG_T0 = lines[69]["start"] - 1.0
END = max(END, SONG_T0 + 88.8)

def sentences(text):
    return [s for s in re.findall(r"[^。？]+[。？]?", text) if s.strip()]

def sent_time(li, si):
    """li行目(1始まり)のsi番目の文の読み始め（文字数で按分）"""
    L = lines[li - 1]
    ss = sentences(L["text"])
    before = sum(len(s) for s in ss[:si])
    return L["start"] + L["dur"] * before / sum(len(s) for s in ss)

# カット: (画像, 開始, 動き)  動き= in / out / left / right
def at(li, si=0):
    return sent_time(li, si)
def after(li):
    return lines[li - 1]["start"] + lines[li - 1]["dur"] + 0.3

CUTS = [
    ("C01", 0.0, "in"), ("C02", at(3), "in"),
    ("C03", at(5), "right"), ("C04", at(7), "in"), ("C05", at(8), "left"),
    ("C06", at(9), "right"), ("C07", at(10), "in"), ("C08", at(12), "out"), ("C09", at(12, 2), "in"),
    ("C10", at(13), "in"), ("C11", at(16), "out"), ("C12", at(17), "in"), ("C13", at(18), "out"),
    ("C14", at(19), "right"), ("C15", at(19, 2), "in"), ("C16", at(20), "in"), ("C17", at(22), "in"),
    ("C18", at(24), "out"),
    ("C19", at(25), "in"), ("C20", at(26), "in"), ("C21", at(28), "out"),
    ("C22", at(29), "right"), ("C23", at(29, 2), "in"), ("C24", at(30), "left"), ("C25", at(31), "in"),
    ("C26", at(32), "in"), ("C27", at(32, 1), "in"),
    ("C28", at(33), "in"), ("C29", at(35, 1), "in"), ("C30", at(35, 3), "out"),
    ("C31", at(36), "right"), ("C32", at(38), "in"), ("C33", at(38, 1), "out"), ("C34", at(39), "in"),
    ("C35", at(40), "in"), ("C36", at(42), "in"), ("C37", at(44), "in"), ("C38", after(44), "out"),
    ("C39", at(45), "in"), ("C40", at(46, 1), "in"), ("C41", at(47), "in"), ("C42", at(49), "in"),
    ("C43", at(50), "in"), ("C44", at(52), "out"),
    ("C45", at(54), "in"),
    ("C46", at(55), "in"),
    ("C47", at(57), "right"), ("C48", at(58), "in"), ("C49", at(62), "in"),
    ("C50", at(63), "in"), ("C51", at(68), "out"), ("C52", at(70), "in"),
    ("C53", at(71), "in"), ("C54", at(73), "in"), ("C53", at(74), "out"), ("C55", at(75), "in"),
    ("C56", at(76), "in"), ("C57", at(78), "out"),
    # 18. エンディング：彼女のその後（公園）
    ("C58", after(78) + 1.5, "in"), ("C59", at(79) - 0.3, "right"), ("C60", at(81) - 0.3, "in"),
    ("C61", after(81) + 1.2, "out"),
]
assert all(CUTS[i][1] + 1.2 < CUTS[i+1][1] for i in range(len(CUTS)-1)), [(CUTS[i][0], round(CUTS[i+1][1]-CUTS[i][1],2)) for i in range(len(CUTS)-1)]
SCENE_START = {"C01", "C03", "C06", "C10", "C14", "C19", "C22", "C28", "C31", "C35", "C39", "C43",
               "C45", "C46", "C47", "C50", "C53", "C56", "C58"}

# ---------- 画像の下ごしらえ（ぼかし・拡大） ----------
def soft_blur(im, box, radius=18, feather=40):
    x, y, w, h = box
    blurred = im.filter(ImageFilter.GaussianBlur(radius))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rectangle([x, y, x + w, y + h], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(feather))
    return Image.composite(blurred, im, mask)

pre = os.path.join(WD, "img"); os.makedirs(pre, exist_ok=True)
for name in sorted({c[0] for c in CUTS}):
    out = os.path.join(pre, name + ".png")
    if os.path.exists(out):
        continue
    im = Image.open(os.path.join(IMG, name + ".webp")).convert("RGB")
    if name == "C21":   # 車体の青帯に映った文字のような模様
        im = soft_blur(im, (660, 790, 380, 190), radius=14, feather=30)
    if name == "C27":   # 速度計の目盛りと数字
        im = soft_blur(im, (1380, 480, 560, 460), radius=22, feather=45)
    # 寄り引き用に 3840x2160 へ（C01 の 1664x936 もここで拡大される）
    im = im.resize((3840, 2160), Image.LANCZOS)
    im.save(out)

# ---------- カットごとの映像 ----------
# 動画素材を使うカット: (ファイル, 動画内の秒, その秒を合わせる絶対時刻)
SUKI_T = lines[45]["start"] + lines[45]["dur"] + 0.5
MOVIE = {"C40": (os.path.join(LONG, "movies", "C40_suki_B.mp4"), 0.2, SUKI_T + 0.3)}  # B版：大きく「す・き」と動く口の出だしを字幕に合わせる
# エンディングはグロックで動かした動画を頭から使う（切り替えの途中から動き出す）
for _c, _s, _m in CUTS:
    if _c in ("C58", "C59", "C60", "C61"):
        MOVIE[_c] = (os.path.join(LONG, "movies", _c + "_grok.mp4"), 0.5, _s)
starts = [c[1] for c in CUTS]
T = []   # i番目とi+1番目のあいだの切り替え時間
for i in range(len(CUTS) - 1):
    T.append(1.0 if CUTS[i + 1][0] in SCENE_START else 0.5)
seg = []
for i, (name, s, mv) in enumerate(CUTS):
    a = 0.0 if i == 0 else s - T[i - 1] / 2
    b = END if i == len(CUTS) - 1 else starts[i + 1] + T[i] / 2
    seg.append((a, b))
    out = os.path.join(WD, f"v{i:02d}.mp4")
    if os.path.exists(out):
        continue
    n = int(round((b - a) * FPS))
    if name in MOVIE:
        mp, vt, at_ = MOVIE[name]
        v0 = vt - (at_ - a)          # 区間の頭に当たる動画内の秒
        hold = max(0.0, -v0)         # 足りない分は最初のコマで止めて待つ
        nn = max(n - 1, 1)
        vf = (f"scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,fps={FPS},"
              f"tpad=start_duration={hold:.3f}:start_mode=clone,"
              f"zoompan=z='1+0.06*on/{nn}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps={FPS},"
              f"format=yuv420p")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(v0, 0.0):.3f}", "-i", mp, "-an", "-vf", vf,
            "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", out])
        print(f"v{i:02d} {name} {b - a:6.2f}s movie v0={v0:.2f} hold={hold:.2f}", flush=True)
        continue
    p = f"(on/{max(n - 1, 1)})"
    zin, zout = "1.0", "1.08"
    if mv == "in":
        z = f"{zin}+0.08*{p}"; x = "iw/2-(iw/zoom/2)"; y = "ih/2-(ih/zoom/2)"
    elif mv == "out":
        z = f"{zout}-0.08*{p}"; x = "iw/2-(iw/zoom/2)"; y = "ih/2-(ih/zoom/2)"
    elif mv == "right":
        z = "1.08"; x = f"(iw-iw/zoom)*{p}"; y = "ih/2-(ih/zoom/2)"
    else:
        z = "1.08"; x = f"(iw-iw/zoom)*(1-{p})"; y = "ih/2-(ih/zoom/2)"
    vf = (f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s=1920x1080:fps={FPS},"
          f"format=yuv420p")
    sh(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(pre, name + ".png"), "-vf", vf,
        "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", out])
    print(f"v{i:02d} {name} {b - a:6.2f}s", flush=True)

# ---------- つなぎ（重ね合わせの切り替え） ----------
vid = os.path.join(WD, "video.mp4")
if not os.path.exists(vid):
    ins, fc = [], []
    for i in range(len(CUTS)):
        ins += ["-i", os.path.join(WD, f"v{i:02d}.mp4")]
    last = "0:v"
    for i in range(len(CUTS) - 1):
        off = starts[i + 1] - T[i] / 2
        kind = "fadeblack" if CUTS[i + 1][0] in SCENE_START else "fade"
        fc.append(f"[{last}][{i + 1}:v]xfade=transition={kind}:duration={T[i]}:offset={off:.3f}[x{i}]")
        last = f"x{i}"
    fc.append(f"[{last}]fade=in:st=0:d=1.5,fade=out:st={END - 3.0:.3f}:d=3.0,format=yuv420p[v]")
    sh(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-r", str(FPS), vid])

# ---------- 音声 ----------
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()

mix = np.zeros(int((END + 1) * SR), dtype=np.float32)
def put(x, t0, gain=1.0):
    i = int(t0 * SR); mix[i:i + len(x)] += x[:len(mix) - i] * gain
for L in lines:
    put(load(L["src"]), L["start"])
L46 = lines[45]
# 「好き」は声なし（口の動きと字幕だけ）
gate = load(os.path.join(AUD, "00_s00_sfx_gate.mp3"))
def faded(x, fi, fo):
    y = x.copy(); a = int(fi * SR); b = int(fo * SR)
    y[:a] *= np.linspace(0, 1, a); y[-b:] *= np.linspace(1, 0, b); return y
put(faded(gate, 0.8, 2.5), 0.0, 0.9)                                  # 冒頭の改札
# 改札〜発車：ショート版の効果音（駅のざわめき・改札と足音・新幹線の発車）
station = load(os.path.join(SH, "se_station.mp3"))
s09 = lines[39]["start"] - 1.0
s10 = lines[44]["start"] - 0.8
k = s09
while k < s10:
    seg_len = min(len(station) / SR, s10 + 1.5 - k)
    put(faded(station[:int(seg_len * SR)], 1.0, 1.0), k, 0.45)
    k += seg_len - 1.0
put(faded(load(os.path.join(SH, "se_gate.mp3")), 0.05, 0.8), after(44) - 0.2, 0.6)
train = load(os.path.join(SH, "se_train.mp3"))
tr_end = lines[48]["start"] + lines[48]["dur"] + lines[48]["pause"]
tlen = min(len(train) / SR, tr_end - s10)
put(faded(train[:int(tlen * SR)], 1.5, 2.5), s10, 0.4)
# エンディング：初夏の公園の環境音（鳥・風・遠くの子どもの声）
park = load(os.path.join(AUD, "se_park.mp3"))
while len(park) / SR < 40:   # 短ければ1秒重ねてつなぐ
    o = SR; park = np.concatenate([park[:-o], park[-o:] * np.linspace(1, 0, o) + park[:o] * np.linspace(0, 1, o), park[o:]])
p0 = after(78) + 1.0
plen = min(len(park) / SR, END - p0)
put(faded(park[:int(plen * SR)], 1.5, 3.0), p0, 0.35)

# ---------- 効果音（場面の音） ----------
SFX = os.path.join(AUD, "sfx")
def looped(x, secs):
    """secs 秒に足りなければ 1 秒重ねてつなぐ"""
    o = SR
    while len(x) / SR < secs:
        x = np.concatenate([x[:-o], x[-o:] * np.linspace(1, 0, o) + x[:o] * np.linspace(0, 1, o), x[o:]])
    return x
def bed(name, t0, t1, gain, fi=1.5, fo=2.0):
    x = looped(load(os.path.join(SFX, name)), t1 - t0)
    put(faded(x[:int((t1 - t0) * SR)], fi, fo), t0, gain)
def Ls(i): return lines[i - 1]["start"]
def Le(i): return lines[i - 1]["start"] + lines[i - 1]["dur"]
bed("office.mp3", Ls(6) - 0.5, Ls(9) - 0.3, 0.22)            # 1. 東京の職場
bed("restaurant.mp3", Ls(9) - 0.3, Le(12) + 1.0, 0.22)       # 2. 職場の食事会
bed("restaurant.mp3", Ls(16) - 0.3, Ls(18) - 0.2, 0.22)      # 3. イタリアン
bed("../se_park.mp3", Ls(19) - 0.5, Le(24) + 1.0, 0.25)  # 4. 初夏の公園
bed("car_drive.mp3", Ls(30) - 0.3, Ls(31) - 0.3, 0.22)      # 6. ドライブ
bed("office.mp3", Ls(33) - 0.3, Ls(36) - 0.5, 0.18)         # 7. 部長に呼び出される
bed("office.mp3", Ls(50) - 0.5, Ls(53) - 0.3, 0.18)         # 11. 倒産の知らせ
bed("car_drive.mp3", Ls(57) - 0.5, Ls(66) - 0.3, 0.26, 2.0, 2.5)  # 14〜15. 最後のドライブ→駅へ
put(load(os.path.join(SFX, "car_door.mp3")), Ls(69) + 0.4, 0.6)   # 15. 車を降りる
put(load(os.path.join(SFX, "phone_vibe.mp3")), Le(71) - 0.2, 0.55)  # 16. 彼女からの電話

# ---------- 音楽（声の間は少し下げる） ----------
BGM = os.path.join(AUD, "bgm")
music = np.zeros_like(mix)
def bgm(name, t0, t1, gain, src_off=0.0, fi=3.0, fo=4.0):
    x = load(os.path.join(BGM, name))[int(src_off * SR):]
    x = x[:int((t1 - t0) * SR)]
    x = faded(x, fi, min(fo, len(x) / SR / 2))
    i = int(t0 * SR); music[i:i + len(x)] += x[:len(music) - i] * gain
bgm("inst_A.m4a", Ls(5) - 1.5, Ls(33) - 1.0, 0.24)          # 出会い〜遠距離の日々
bgm("inst_C.m4a", Ls(33) - 0.5, Ls(40) - 1.0, 0.22)         # 会社の危機〜5回目の再会
bgm("inst_B.m4a", Ls(50) - 1.0, Ls(70) - 0.3, 0.22)         # 倒産〜駅で
bgm_main = music.copy(); music[:] = 0
bgm("song_shizukana_ending.m4a", SONG_T0, END, 0.26, fi=2.5, fo=3.5)   # 反対の席〜最後まで
song = music.copy(); music = bgm_main
# 声が出ている間は音楽を 6dB 下げる（前後 0.4 秒でなめらかに）
speech = np.zeros(len(music), dtype=np.float32)
for L in lines:
    speech[int((L["start"] - 0.2) * SR):int((L["start"] + L["dur"] + 0.2) * SR)] = 1.0
k = int(0.4 * SR)
cs = np.concatenate([[0.0], np.cumsum(speech, dtype=np.float64)])
idx = np.arange(len(speech))
speech = ((cs[np.minimum(idx + k // 2, len(speech))] - cs[np.maximum(idx - k // 2, 0)]) / k).astype(np.float32)
mix += music * (1.0 - 0.5 * speech)
mix += song * (1.0 - 0.7 * speech)   # 歌は声とぶつかるので、セリフの間は深めに下げる
wav = os.path.join(WD, "mix.wav")
pcm = np.clip(mix, -1, 1)
sh_in = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", wav],
                       input=pcm.tobytes(), check=True)

# ---------- 字幕（ASS） ----------
def wrap(s, n=24):
    if len(s) <= n:
        return s
    mid = len(s) // 2
    cands = [i + 1 for i, ch in enumerate(s) if ch in "、。？" and i + 1 < len(s)]
    cut = min(cands, key=lambda i: abs(i - mid)) if cands else mid
    if abs(cut - mid) > 9:
        cut = mid
    return s[:cut] + r"\N" + s[cut:]

def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

ev = []
for i, L in enumerate(lines):
    ss = sentences(L["text"]); total = sum(len(s) for s in ss); acc = 0
    for j, s in enumerate(ss):
        t0 = L["start"] + L["dur"] * acc / total
        acc += len(s)
        t1 = L["start"] + L["dur"] * acc / total
        if j == len(ss) - 1:
            t1 = L["start"] + L["dur"] + min(L["pause"], 0.7)
        body = s.rstrip("。") if L["role"] == "N" else s
        if L["role"] != "N":
            body = "「" + body + "」"
        style = "N" if L["role"] == "N" else "Talk"
        ev.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},{style},,0,0,0,,{wrap(body)}")
ev.append(f"Dialogue: 0,{ts(SUKI_T + 0.3)},{ts(SUKI_T + dur(SUKI) + 0.6)},Talk,,0,0,0,,「好き」")
ass = os.path.join(WD, "subs.ass")
open(ass, "w", encoding="utf-8").write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: N,Noto Serif CJK JP,54,&H00FFFFFF,&H00FFFFFF,&H64000000,&H96000000,0,0,0,0,100,100,2,0,1,3,2,2,120,120,70,1
Style: Talk,Noto Serif CJK JP,56,&H00E6F4FF,&H00FFFFFF,&H64000000,&H96000000,1,0,0,0,100,100,2,0,1,3,2,2,120,120,70,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

# ---------- 仕上げ ----------
final = os.path.join(WD, "long_final.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav,
    "-vf", f"subtitles={ass}", "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", final])
light = os.path.join(WD, "long_1080p_light.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-i", final, "-c:v", "libx264", "-preset", "slow", "-b:v", "2200k",
    "-maxrate", "3000k", "-bufsize", "6000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", light])
json.dump({"end": END, "cuts": [{"cut": c[0], "start": round(c[1], 2)} for c in CUTS],
           "lines": [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in L.items()} for L in lines]},
          open(os.path.join(WD, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("END", round(END, 2), final, light)
