"""ホモ・サピエンス ロング版（1920x1080, 30fps）。
動画素材4か所（clips/A.mp4〜D.mp4）＋残りはコードで描画。素材が無い所は仮画面になる。
使い方: python3 render_long.py            → video_only.mp4 と timing.json
        python3 render_long.py --preview 3,20,...  → prev_*.png
"""
import math, random, subprocess, sys, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
NF = "/usr/share/fonts/opentype/noto/"
SB, SK, GB, GM = NF + "NotoSerifCJK-Bold.ttc", NF + "NotoSerifCJK-Black.ttc", NF + "NotoSansCJK-Bold.ttc", NF + "NotoSansCJK-Medium.ttc"
_fc = {}
def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s, index=0)
    return _fc[(p, s)]
WHITE = (240, 236, 226); GOLD = (232, 192, 116); DIM = (112, 118, 122)
RED = (200, 72, 58); GREY = (150, 150, 150); LINE = (170, 155, 125)

# ---------- ナレーションの時刻 ----------
LINES = open("lines.txt").read().strip().split("\n"); N = len(LINES)
DUR = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", f"vo/{i:02d}.mp3"]).decode()) for i in range(1, N + 1)]
#            L1   L2   L3   L4   L5   L6   L7   L8   L9  L10  L11  L12  L13  L14  L15  L16  L17  L18  L19  L20  L21
GAP = [4.6, 1.0, 0.6, 0.6, 1.0, 0.5, 1.0, 0.7, 1.0, 0.9, 1.0, 0.5, 1.0, 0.6, 0.7, 1.0, 0.6, 1.3, 0.6, 1.2, 1.0]
T = []; t = 0
for g, d in zip(GAP, DUR):
    t += g; T.append(t); t += d
TOTAL = t + 4.5
def L(i, x=0.0): return T[i - 1] + x          # i行目（1始まり）の開始＋x秒
def E(i): return T[i - 1] + DUR[i - 1]        # i行目の終わり

# 動画素材の枠（開始, 終了, 説明）
CLIPS = {
    "A": (0.0, L(2) - 0.3, "オープニング：氷期の大地を歩くサピエンスの小さな群れ"),
    "B": (L(7) - 0.6, L(8) - 0.3, "雪と寒さの中のネアンデルタール人"),
    "C": (L(11) - 0.6, L(13) - 0.3, "焚き火のそば、祖母や仲間が子どもを囲む"),
    "D": (L(20) - 0.7, L(21) - 0.3, "朝の光の中、群れが歩き続ける"),
}

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def prog(t, a, d=0.5): return ease((t - a) / d)
def win(t, a, b, fi=0.4, fo=0.4): return min(prog(t, a, fi), 1 - prog(t, b - fo, fo))

# ---------- 背景 ----------
def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    top = np.array([14, 18, 24]); bot = np.array([26, 20, 16])
    base = top * (1 - y[..., None]) + bot * y[..., None]
    r = np.sqrt((x * 0.8) ** 2 + ((y - 0.45) * 1.4) ** 2)
    glow = np.clip(1 - r, 0, 1)[..., None] ** 2 * np.array([38, 30, 20])
    vig = np.clip(1.15 - 0.55 * r, 0, 1)[..., None]
    return np.clip((base + glow) * vig, 0, 255).astype(np.float32)
BG = make_bg()
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 4.5, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(6)]
random.seed(7)
DUST = [(random.random() * W, random.random() * H, random.uniform(1.2, 3.0), random.uniform(4, 14),
         random.uniform(0, 6.28), random.uniform(0.15, 0.45)) for _ in range(90)]

def code_bg(t):
    g = GRAIN[int(t * 12) % 6].repeat(2, 0).repeat(2, 1)
    im = Image.fromarray(np.clip(BG + g, 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay)
    for x0, y0, r, sp, ph, a in DUST:
        yy = (y0 - sp * t) % H; xx = x0 + 18 * math.sin(t * 0.3 + ph)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(230, 200, 150, int(255 * a * (0.6 + 0.4 * math.sin(t * 0.8 + ph)))))
    im.alpha_composite(lay); return im

# ---------- 動画素材 ----------
class Clip:
    def __init__(self, key):
        self.key = key; self.a, self.b, self.desc = CLIPS[key]
        self.path = f"clips/{key}.mp4"; self.ok = os.path.exists(self.path)
        self.proc = None; self.idx = -1; self.frame = None
        if self.ok:
            self.len = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                       "-of", "csv=p=0", self.path]).decode())
            cfg = json.load(open("clips/clips.json")).get(key, {}) if os.path.exists("clips/clips.json") else {}
            self.ss = cfg.get("ss", 0); self.use = cfg.get("dur", self.len - self.ss)
            self.crop = cfg.get("crop"); self.grade = cfg.get("grade", "")
            self.k = max(1.0, (self.b - self.a) / self.use)
    def vf(self):
        f = f"trim=start={self.ss}:duration={self.use},setpts=PTS-STARTPTS"
        if self.k > 1.0001: f += f",setpts={self.k:.4f}*PTS"
        if self.crop: f += f",crop={self.crop}"
        f += ",scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,unsharp=5:5:0.5"
        if self.grade == "warm": f += ",colorbalance=rs=0.06:bs=-0.06:rm=0.05:bm=-0.05"
        f += f",eq=saturation=0.9,fps={FPS},tpad=stop_mode=clone:stop_duration=30"
        return f
    def get(self, t, seq):
        n = int(round((t - self.a) * FPS))
        if not seq:
            out = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", self.path, "-vf", self.vf() + f",select=eq(n\\,{n})",
                   "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
            return Image.frombytes("RGB", (W, H), out)
        if self.proc is None:
            self.proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", self.path, "-vf", self.vf(),
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        while self.idx < n:
            buf = self.proc.stdout.read(W * H * 3)
            if len(buf) == W * H * 3: self.frame = Image.frombytes("RGB", (W, H), buf)
            self.idx += 1
        return self.frame
CL = {k: Clip(k) for k in CLIPS}

def clip_layer(t, seq):
    """素材の上に乗る画面（無ければ仮画面）。不透明度も返す"""
    for k, c in CL.items():
        if c.a - 0.6 <= t <= c.b + 0.6:
            a = 1.0 if k == "A" and t < 1 else min(prog(t, c.a - 0.3, 0.6), 1 - prog(t, c.b - 0.3, 0.6))
            if a <= 0: return None, 0, k
            if c.ok:
                im = c.get(min(max(t, c.a), c.b), seq).convert("RGBA")
            else:
                im = code_bg(t); d = ImageDraw.Draw(im)
                d.rounded_rectangle([160, 120, W - 160, H - 200], radius=24, outline=(90, 90, 90, 255), width=3, fill=(30, 32, 36, 255))
                d.text((W - 200, 160), f"映像{k}（Midjourney素材）{c.b - c.a:.1f}秒", font=F(GB, 34), fill=(120, 120, 120), anchor="ra")
                d.text((W - 200, 210), c.desc, font=F(GM, 28), fill=(100, 100, 100), anchor="ra")
            # 下と左を暗くして文字を読みやすく
            sh = Image.new("RGBA", (W, H)); ar = np.zeros((H, W), np.uint8)
            yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(0, 1, W)[None, :]
            if k == "C":  # 人物が画面いっぱいなので、上に暗い帯を作って文字を置く
                m = np.clip((yy - 0.62) / 0.38, 0, 1) * 170 + np.clip((0.20 - yy) / 0.20, 0, 1) * 200 + 0 * xx
            else:
                m = np.clip((yy - 0.62) / 0.38, 0, 1) * 170 + np.clip((0.45 - xx) / 0.45, 0, 1) * 120
            sh.putalpha(Image.fromarray(np.clip(m, 0, 200).astype(np.uint8)))
            im.alpha_composite(sh)
            return im, a, k
    return None, 0, None

# ---------- 描画部品 ----------
def txt(lay, xy, s, font, col, a=1.0, rise=0.0, anchor="mm", shadow=True):
    if a <= 0: return
    d = ImageDraw.Draw(lay); x, y = xy[0], xy[1] + 26 * (1 - rise); A = int(255 * a)
    if shadow: d.text((x + 4, y + 5), s, font=font, fill=(0, 0, 0, int(A * 0.75)), anchor=anchor)
    d.text((x, y), s, font=font, fill=col + (A,), anchor=anchor)
def pop(lay, t, a, xy, s, font, col, out=None, dur=0.45, anchor="mm", alpha=1.0):
    p = prog(t, a, dur); o = 1 - prog(t, out, 0.4) if out is not None else 1
    txt(lay, xy, s, font, col, a=p * o * alpha, rise=p, anchor=anchor)
def strike(lay, t, a, x0, y, x1, col=RED, w=10, dur=0.35):
    p = prog(t, a, dur)
    if p > 0: ImageDraw.Draw(lay).line([(x0, y), (x0 + (x1 - x0) * p, y)], fill=col + (255,), width=w)
def tw(s, f): return ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(s, font=f)
def strike_text(lay, t, a, cx, y, s, f, **kw):
    w = tw(s, f); strike(lay, t, a, cx - w / 2 - 20, y + 6, cx + w / 2 + 20, **kw)
def boxc(lay, rect, label, font, col, a, fill=(20, 22, 26)):
    if a <= 0: return
    d = ImageDraw.Draw(lay); A = int(255 * a)
    d.rounded_rectangle(rect, radius=18, outline=col + (A,), width=4, fill=fill + (int(230 * a),))
    d.text(((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2), label, font=font, fill=col + (A,), anchor="mm")
def bar(lay, x, y, wmax, h, frac, col, label, val):
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x, y, x + wmax, y + h], radius=h // 2, fill=(255, 255, 255, 18))
    if frac > 0.02: d.rounded_rectangle([x, y, x + wmax * frac, y + h], radius=h // 2, fill=col + (255,))
    d.text((x - 28, y + h / 2), label, font=F(GB, 38), fill=col + (255,), anchor="rm")
    if val and frac > 0.3: d.text((x + wmax * frac + 24, y + h / 2), val, font=F(GM, 34), fill=col + (int(255 * min(1, frac)),), anchor="lm")
def sub_layer(): return Image.new("RGBA", (W, H))

# ---------- コードの場面 ----------
def sc_reasons(t):  # L2〜L4
    a, b = L(2) - 0.3, L(5) - 0.4
    if not a <= t <= b: return None
    s = sub_layer(); dimq = prog(t, L(4), 0.6)
    k = 1 - 0.85 * dimq
    pop(s, t, L(2), (W / 2, 210), "よく語られる説明", F(SB, 60), DIM, alpha=k)
    items = [("頭が良かった", 1.6), ("道具が優れていた", 3.4), ("狩りが上手だった", 5.6)]
    for j, (lab, x) in enumerate(items):
        cx = W / 2 + (j - 1) * 560; p = prog(t, L(2, x), 0.45)
        boxc(s, [cx - 240, 340 + 26 * (1 - p), cx + 240, 470 + 26 * (1 - p)], lab, F(GB, 50), WHITE, p * k)
        pa = prog(t, L(3, 0.4), 0.6)
        if pa > 0:
            d = ImageDraw.Draw(s); ex = cx + (W / 2 - cx) * pa * 0.85; ey = 480 + 150 * pa
            d.line([(cx, 480), (ex, ey)], fill=LINE + (int(200 * k),), width=4)
    p3 = prog(t, L(3, 0.7), 0.5)
    boxc(s, [W / 2 - 360, 650 + 26 * (1 - p3), W / 2 + 360, 790 + 26 * (1 - p3)], "強かったから、勝った", F(SK, 60), GOLD, p3 * k, fill=(46, 36, 22))
    pop(s, t, L(3, 2.4), (W / 2 + 400, 720), "＝「強さの物語」", F(SB, 46), GOLD, anchor="lm", alpha=k)
    pop(s, t, L(4, 0.2), (W / 2, 520), "それだけで、説明していいのだろうか？", F(SK, 78), WHITE, dur=0.6)
    return s, win(t, a, b)

def sc_compare(t):  # L5〜L6
    a, b = L(5) - 0.4, L(7) - 0.6
    if not a <= t <= b: return None
    s = sub_layer()
    pop(s, t, a + 0.1, (W / 2, 170), "ネアンデルタール人は、弱かったのか？", F(SK, 68), WHITE)
    X, BW = 760, 760
    p1 = prog(t, L(5, 1.9), 1.0)
    txt(s, (W / 2, 305), "脳の大きさ", F(GB, 42), DIM, a=prog(t, L(5, 0.3), 0.4))
    if t > L(5, 0.3):
        bar(s, X, 365, BW, 50, 0.86 * p1, WHITE, "サピエンス", "")
        bar(s, X, 440, BW, 50, 0.95 * p1, GOLD, "ネアンデルタール人", "むしろ大きい？")
    p2 = prog(t, L(6, 0.6), 1.0)
    txt(s, (W / 2, 575), "体格・力", F(GB, 42), DIM, a=prog(t, L(6, 0.1), 0.4))
    if t > L(6, 0.1):
        bar(s, X, 635, BW, 50, 0.70 * p2, WHITE, "サピエンス", "")
        bar(s, X, 710, BW, 50, 0.95 * p2, GOLD, "ネアンデルタール人", "がっしり")
    txt(s, (W - 150, 820), "※傾向を示すイメージ・諸説あり", F(GM, 28), DIM, a=prog(t, L(5, 1), 0.5), anchor="rm", shadow=False)
    return s, win(t, a, b)

def sc_adapted(t):  # L8
    a, b = L(8) - 0.3, L(9) - 0.5
    if not a <= t <= b: return None
    s = sub_layer()
    pop(s, t, L(8, 0.8), (W / 2 - 230, 330), "その土地、", F(SB, 66), DIM)
    pop(s, t, L(8, 1.8), (W / 2 + 230, 330), "その環境に、", F(SB, 66), DIM)
    pop(s, t, L(8, 3.0), (W / 2, 530), "深く適応しきった身体", F(SK, 110), GOLD, dur=0.6)
    pop(s, t, L(8, 4.2), (W / 2, 690), "── 決して、弱かったわけではない", F(GM, 40), WHITE)
    return s, win(t, a, b)

def sc_notstrength(t):  # L9〜L10
    a, b = L(9) - 0.5, L(11) - 0.6
    if not a <= t <= b: return None
    s = sub_layer(); o = 1 - prog(t, L(10) - 0.5, 0.5)
    pop(s, t, L(9, 0.9), (W / 2, 300), "勝敗を分けたのは", F(SB, 64), DIM, alpha=o)
    f = F(SK, 130); pop(s, t, L(9, 2.4), (W / 2, 480), "個体の強さ", f, WHITE, alpha=o)
    if o > 0.5: strike_text(s, t, L(9, 3.6), W / 2, 490, "個体の強さ", f, w=12)
    pop(s, t, L(9, 3.9), (W / 2, 660), "ではなかった？", F(SB, 64), GOLD, alpha=o)
    pop(s, t, L(10, 0.1), (W / 2, 380), "サピエンスには", F(SB, 66), DIM)
    pop(s, t, L(10, 1.0), (W / 2, 540), "ある特徴があった", F(SK, 104), GOLD, dur=0.6)
    return s, win(t, a, b)

CX, CY, R = W / 2, 500, 270
NODES = [("母", -90), ("祖母", -18), ("仲間", 54), ("仲間", 126), ("仲間", 198)]
def sc_network(t):  # L13〜L14
    a, b = L(13) - 0.7, L(15) - 0.5
    if not a <= t <= b: return None
    s = sub_layer(); d = ImageDraw.Draw(s)
    others = prog(t, L(13, 1.9), 0.6); weak = prog(t, L(14, 0.4), 0.5); guard = prog(t, L(14, 1.9), 0.5)
    for k, (name, ang) in enumerate(NODES):
        p = prog(t, a + 0.3, 0.5) if k == 0 else prog(t, L(13, 1.9) + 0.18 * k, 0.5)
        if p <= 0: continue
        x = CX + R * math.cos(math.radians(ang)); y = CY + R * math.sin(math.radians(ang))
        dim = weak if k == 0 else 0
        col = tuple(int(c * (1 - dim) + 80 * dim) for c in GOLD)
        lw = (12 * (1 - others) + 4) if k == 0 else 4 + 6 * guard
        ex = x + (CX - x) * p * 0.72; ey = y + (CY - y) * p * 0.72
        d.line([(x, y), (ex, ey)], fill=col + (int(230 * p),), width=int(lw))
        if k > 0:
            px = CX + R * math.cos(math.radians(NODES[k - 1][1])); py = CY + R * math.sin(math.radians(NODES[k - 1][1]))
            d.line([(px, py), (x, y)], fill=LINE + (int(90 * p * (0.5 + guard)),), width=3)
        rr = 68
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(20, 22, 26, int(240 * p)), outline=col + (int(255 * p),), width=5)
        d.text((x, y), name, font=F(GB, 42 if len(name) == 1 else 36), fill=col + (int(255 * p),), anchor="mm")
    if others > 0:
        x0 = CX + R * math.cos(math.radians(NODES[-1][1])); y0 = CY + R * math.sin(math.radians(NODES[-1][1]))
        x1 = CX + R * math.cos(math.radians(NODES[0][1])); y1 = CY + R * math.sin(math.radians(NODES[0][1]))
        d.line([(x0, y0), (x1, y1)], fill=LINE + (int(90 * others * (0.5 + guard)),), width=3)
    pc = prog(t, a + 0.1, 0.5); rc = 90 + 8 * guard * (0.5 + 0.5 * math.sin(t * 3))
    d.ellipse([CX - rc, CY - rc, CX + rc, CY + rc], fill=(60, 46, 26, int(255 * pc)), outline=GOLD + (int(255 * pc),), width=6)
    d.text((CX, CY), "子ども", font=F(GB, 42), fill=WHITE + (int(255 * pc),), anchor="mm")
    # 左右の言葉
    pop(s, t, a + 0.3, (330, 380), "一人の母親が", F(SB, 52), DIM, out=L(14) - 0.3)
    pop(s, t, L(13, 0.9), (330, 470), "すべてを背負う？", F(SK, 58), WHITE, out=L(13, 2.0))
    pop(s, t, L(13, 2.2), (330, 470), "背負わなくていい", F(SK, 58), GOLD, out=L(14) - 0.3)
    pop(s, t, L(14, 0.5), (CX + 140, CY - R - 10), "← 弱っていても", F(GB, 36), GREY, anchor="lm")
    pop(s, t, L(14, 1.9), (1590, 430), "群れ全体で", F(SB, 52), DIM)
    pop(s, t, L(14, 2.6), (1590, 520), "守り、育てる", F(SK, 62), GOLD)
    return s, win(t, a, b)

def sc_chart(t):  # L15〜L17
    a, b = L(15) - 0.5, L(18) - 0.6
    if not a <= t <= b: return None
    s = sub_layer(); d = ImageDraw.Draw(s)
    pop(s, t, a + 0.1, (W / 2, 140), "人口は、減りにくくなる", F(SK, 64), GOLD, out=L(16) - 0.2)
    pop(s, t, L(16, 0.2), (W / 2, 140), "一方、ネアンデルタール人は…", F(SK, 64), WHITE, out=L(17) - 0.2)
    pop(s, t, L(17, 0.1), (W / 2, 140), "環境が変わったとき", F(SK, 64), WHITE)
    x0, x1, y0, y1 = 300, 1620, 250, 820
    pa = prog(t, a + 0.2, 0.4); A = int(255 * pa)
    d.line([(x0, y1), (x1, y1)], fill=DIM + (A,), width=3); d.line([(x0, y0), (x0, y1)], fill=DIM + (A,), width=3)
    d.text((x1, y1 + 36), "時間 →", font=F(GM, 32), fill=DIM + (A,), anchor="rm")
    d.text((x0 + 12, y0 - 10), "人口", font=F(GM, 32), fill=DIM + (A,), anchor="lm")
    d.text((x0, y1 + 36), "※考え方を示すイメージ図", font=F(GM, 26), fill=DIM + (A,), anchor="lm")
    # 環境の変化の帯
    pb = prog(t, L(17, 0.2), 0.6)
    if pb > 0:
        bx0 = x0 + (x1 - x0) * 0.52; bx1 = x0 + (x1 - x0) * 0.66
        d.rectangle([bx0, y0, bx1, y1], fill=(120, 150, 190, int(40 * pb)))
        d.text(((bx0 + bx1) / 2, y0 + 30), "環境の変化", font=F(GB, 34), fill=(170, 195, 225, int(255 * pb)), anchor="mm")
    # 線：L15で前半、L17で後半
    u = 0.5 * prog(t, L(15, 0.2), 2.2) + 0.5 * prog(t, L(17, 0.6), 4.5)
    random.seed(4); wig = [random.uniform(-1, 1) for _ in range(201)]
    def sap(v): return 0.42 + 0.10 * v + (-0.06 * math.exp(-((v - 0.6) / 0.06) ** 2)) + 0.22 * max(0, v - 0.6) + 0.03 * math.sin(v * 19) + 0.01 * wig[int(v * 200)]
    def nea(v): return 0.50 + 0.03 * math.sin(v * 15 + 1) - (0.40 * ease((v - 0.52) / 0.42)) + 0.01 * wig[int(v * 200)]
    for f, col, w in [(nea, GREY, 7), (sap, GOLD, 9)]:
        pts = [(x0 + (x1 - x0) * (i / 200), y1 - (y1 - y0) * max(0.03, f(i / 200))) for i in range(int(200 * u) + 1)]
        if len(pts) > 1: d.line(pts, fill=col + (255,), width=w, joint="curve")
    la = prog(t, L(15, 1.5), 0.4)
    if u > 0.1:
        v = u; ys = y1 - (y1 - y0) * sap(v); yn = y1 - (y1 - y0) * max(0.03, nea(v)); xl = x0 + (x1 - x0) * v + 18
        up = ys <= yn  # サピエンスが上
        d.text((xl, ys + (-30 if up else 30)), "サピエンス", font=F(GB, 34), fill=GOLD + (int(255 * la),), anchor="lm")
        d.text((xl, yn + (30 if up else -30)), "ネアンデルタール人", font=F(GB, 34), fill=GREY + (int(255 * la),), anchor="lm")
    # L16 コストの注記
    pc = win(t, L(16, 0.8), L(17, 4.0)) if t < L(17, 4.0) else 0
    if pc > 0:
        bx, by = 520, 330
        d.rounded_rectangle([bx, by, bx + 560, by + 150], radius=16, fill=(28, 28, 30, int(235 * pc)), outline=GREY + (int(255 * pc),), width=3)
        d.text((bx + 30, by + 45), "寒冷地に特化した身体", font=F(GB, 38), fill=WHITE + (int(255 * pc),), anchor="lm")
        pk = prog(t, L(16, 3.0), 0.4)
        d.text((bx + 30, by + 105), "→ 維持するコストが高い？", font=F(GB, 38), fill=GOLD + (int(255 * pc * pk),), anchor="lm")
    pop(s, t, L(17, 3.6), (x0 + (x1 - x0) * 0.84, y1 - 230), "静かに、重荷に", F(SB, 46), GREY)
    return s, win(t, a, b)

def sc_finale(t):  # L18〜L19
    a, b = L(18) - 0.6, L(20) - 0.7
    if not a <= t <= b: return None
    s = sub_layer()
    pop(s, t, L(18), (W / 2, 380), "勝ったのではない。", F(SK, 104), WHITE, dur=0.6)
    pop(s, t, L(19), (W / 2, 580), "減らなかっただけ、", F(SK, 116), GOLD, dur=0.6)
    pop(s, t, L(19, 1.2), (W / 2, 740), "かもしれない。", F(SB, 72), WHITE, dur=0.6)
    return s, win(t, a, b, fi=0.6)

def sc_end(t):  # L21＋余韻
    a = L(21) - 0.3
    if t < a: return None
    s = sub_layer(); f = F(SK, 100)
    pop(s, t, L(21, 0.1), (W / 2, 260), "それは、", F(SB, 60), DIM)
    pop(s, t, L(21, 0.8), (W / 2, 400), "強さの物語", f, WHITE)
    strike_text(s, t, L(21, 2.3), W / 2, 410, "強さの物語", f, w=11)
    pop(s, t, L(21, 2.5), (W / 2, 530), "というより", F(SB, 56), DIM)
    pop(s, t, L(21, 3.2), (W / 2, 690), "続けやすさの物語", F(SK, 124), GOLD, dur=0.7)
    pop(s, t, E(21) + 1.0, (W / 2, 880), "ホモ・サピエンス", F(SB, 44), DIM, dur=0.8)
    return s, min(prog(t, a, 0.5), 1 - prog(t, TOTAL - 1.0, 1.0))

TITLE_OV = Image.open("title_overlay.png").convert("RGBA")
TITLE_SH = Image.open("title_shadow.png").convert("RGBA")
SCENES = [sc_reasons, sc_compare, sc_adapted, sc_notstrength, sc_network, sc_chart, sc_finale, sc_end]

# ---------- 素材の上の言葉 ----------
def on_clip(s, t, k):
    if k == "A":
        ta = min(prog(t, 0.6, 1.0), 1 - prog(t, 4.0, 0.6))  # Canvaでデザインしたタイトル
        if ta > 0:
            s.alpha_composite(mul_alpha(TITLE_SH.copy(), ta))
            ti = TITLE_OV.copy(); dy = int(14 * (1 - prog(t, 0.6, 1.4)))
            lay = Image.new("RGBA", (W, H)); lay.paste(ti, (0, dy)); s.alpha_composite(mul_alpha(lay, ta))
        pop(s, t, L(1, 0.2), (W / 2, 190), "なぜ、サピエンスだけが", F(SK, 88), WHITE, out=L(2) - 0.7)
        pop(s, t, L(1, 1.2), (W / 2, 310), "生き残ったのか。", F(SK, 88), GOLD, out=L(2) - 0.7)
    if k == "B":
        pop(s, t, L(7, 0.2), (140, 210), "寒冷な氷期のヨーロッパ", F(SB, 48), WHITE, anchor="lm")
        pop(s, t, L(7, 2.0), (140, 310), "何十万年も、生き延びた", F(SK, 60), GOLD, anchor="lm")
    if k == "C":
        f = F(SK, 56); out = L(11, 4.4)
        words = [("母親", 0.2, WHITE), ("・", 1.5, DIM), ("祖母", 1.7, WHITE), ("・", 2.4, DIM), ("血のつながらない仲間", 2.5, GOLD)]
        x = W / 2 - sum(tw(w, f) + 30 for w, _, _ in words) / 2
        for w, at_, col in words:
            pop(s, t, L(11, at_), (x, 78), w, f, col, out=out, anchor="lm"); x += tw(w, f) + 30
        pop(s, t, L(11, 4.7), (W / 2, 78), "みんなで、子どもを育てる", F(SK, 60), GOLD)
    if k == "D":
        f = F(SB, 52)
        pop(s, t, L(20, 0.9), (140, 130), "個体として最強", f, WHITE, anchor="lm")
        p = prog(t, L(20, 2.6), 0.35)
        if p > 0: ImageDraw.Draw(s).line([(130, 140), (130 + (tw("個体として最強", f) + 20) * p, 140)], fill=RED + (255,), width=9)
        pop(s, t, L(20, 3.8), (140, 240), "集団として", F(SB, 52), WHITE, anchor="lm")
        pop(s, t, L(20, 4.4), (140, 330), "増えやすく、減りにくい", F(SK, 66), GOLD, anchor="lm")
        pop(s, t, L(20, 7.0), (140, 430), "→ 世界の主流へ", F(SB, 52), WHITE, anchor="lm")

# ---------- 字幕 ----------
NO_CAP = {1, 18, 19, 21}
def wrap(s, n=27):
    if len(s) <= n: return [s]
    h = len(s) / 2
    cands = [i for i, c in enumerate(s[:-1]) if c in "、。"]
    cut = min(cands, key=lambda i: abs(i + 1 - h)) if cands else int(h) - 1
    if abs(cut + 1 - h) > 8: cut = int(h) - 1
    r = [s[:cut + 1], s[cut + 1:]]
    return r
def captions(lay, t):
    d = ImageDraw.Draw(lay)
    for i in range(1, N + 1):
        if i in NO_CAP: continue
        a = min(prog(t, L(i) - 0.1, 0.2), 1 - prog(t, E(i) + 0.15, 0.2))
        if a <= 0: continue
        rows = wrap(LINES[i - 1]); lh = 60; y0 = 975 - lh * (len(rows) - 1)
        for k, r in enumerate(rows):
            d.text((W / 2, y0 + k * lh), r, font=F(GB, 44), fill=WHITE + (int(255 * a),), anchor="mm",
                   stroke_width=6, stroke_fill=(0, 0, 0, int(220 * a)))

def mul_alpha(im, a):
    if a < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im

def frame(t, seq=False):
    im = code_bg(t)
    cim, ca, k = clip_layer(t, seq)
    if cim is not None and ca > 0:
        im = Image.blend(im, cim, ca) if ca < 1 else cim
    for fn in SCENES:
        r = fn(t)
        if r is None: continue
        s, a = r
        if a > 0: im.alpha_composite(mul_alpha(s, a))
    if k and ca > 0:
        s = sub_layer(); on_clip(s, t, k); im.alpha_composite(mul_alpha(s, ca))
    top = sub_layer(); captions(top, t); im.alpha_composite(top)
    f = min(prog(t, 0, 0.6), 1 - prog(t, TOTAL - 0.5, 0.5))
    if f < 1: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, f)
    return im.convert("RGB")

if __name__ == "__main__":
    json.dump({"T": T, "DUR": DUR, "TOTAL": TOTAL, "CLIPS": {k: [v[0], v[1]] for k, v in CLIPS.items()}}, open("timing.json", "w"), ensure_ascii=False)
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        for s in sys.argv[2].split(","): frame(float(s)).save(f"prev_{float(s):06.1f}.png")
        sys.exit()
    n = int(TOTAL * FPS); out = os.environ.get("OUT", "video_only.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / FPS, seq=True).tobytes())
        if i % 300 == 0: print(f"{i}/{n}", flush=True)
    p.stdin.close(); p.wait()
