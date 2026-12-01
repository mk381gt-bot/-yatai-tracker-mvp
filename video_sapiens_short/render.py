"""ホモ・サピエンス ショート動画（1080x1920, 30fps）をコードだけで描画する。
使い方: python3 render.py [--preview 秒,秒,...]
"""
import math, random, subprocess, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
import os
VO = os.environ.get("VO", "vo")
OUT = os.environ.get("OUT", "video_only.mp4")
SB = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SK = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
GB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
GM = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
_fc = {}
def F(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s, index=0)
    return _fc[k]

WHITE = (240, 236, 226); GOLD = (232, 192, 116); DIM = (110, 116, 120)
RED = (200, 72, 58); GREY = (150, 150, 150); LINE = (170, 155, 125)

# ---- ナレーションの時刻 ----
DUR = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", f"{VO}/{i:02d}.mp3"]).decode()) for i in range(1, 11)]
GAP_BEFORE = [0.6, 0.5, 0.6, 0.35, 0.7, 0.7, 0.5, 1.0, 0.5, 1.1] if VO == "vo" else [0.6, 0.6, 0.7, 0.4, 0.8, 0.8, 0.6, 1.4, 0.6, 1.2]
T = []; t = 0
for g, d in zip(GAP_BEFORE, DUR):
    t += g; T.append(t); t += d
TOTAL = t + 2.6

# 演出のタイミングは最初の音声（v2）基準の秒で書いてある。
# 別の音声では、文中の間（ま）を目印に区切りごとに伸縮して合わせる。
OLD_DUR = [4.414694, 2.951837, 5.799184, 3.369796, 5.146122, 10.527347, 7.183673, 1.515102, 2.455510, 6.217143]
ANCHORS = {  # 行番号: (v2の目印秒, 新音声の目印秒) ※ v4 用
    5: ([0, 2.06, 3.86, 5.33, 8.13], [0, 1.24, 2.84, 3.68, 5.78]),
    6: ([0, 1.78, 4.57, 5.52], [0, 1.53, 3.54, 4.21]),
    9: ([0, 1.53, 3.94], [0, 0.83, 3.03]),
}
def at(i, x):
    if x < 0 or VO == "vo": return T[i] + x
    if x >= OLD_DUR[i]: return T[i] + DUR[i] + (x - OLD_DUR[i])
    o, n = ANCHORS.get(i, ([0], [0]))
    return T[i] + float(np.interp(x, o + [OLD_DUR[i]], n + [DUR[i]]))
LINES = open("lines.txt").read().strip().split("\n")

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def prog(t, a, d=0.5): return ease((t - a) / d)

# ---- 背景（共通） ----
def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    top = np.array([14, 18, 24]); bot = np.array([26, 20, 16])
    base = top[None, None, :] * (1 - y[..., None]) + bot[None, None, :] * y[..., None]
    r = np.sqrt(x ** 2 + ((y - 0.45) * 1.6) ** 2)
    glow = np.clip(1 - r, 0, 1)[..., None] ** 2 * np.array([38, 30, 20])
    vig = np.clip(1.15 - 0.55 * r, 0, 1)[..., None]
    img = (base + glow) * vig
    return np.clip(img, 0, 255).astype(np.float32)
BG = make_bg()
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 5, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(6)]
random.seed(7)
DUST = [(random.random() * W, random.random() * H, random.uniform(1.2, 3.2), random.uniform(4, 14),
         random.uniform(0, 6.28), random.uniform(0.15, 0.5)) for _ in range(70)]

def base_frame(t):
    g = GRAIN[int(t * 12) % 6].repeat(2, 0).repeat(2, 1)
    im = Image.fromarray(np.clip(BG + g, 0, 255).astype(np.uint8))
    lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay)
    for x0, y0, r, sp, ph, a in DUST:
        yy = (y0 - sp * t) % H; xx = x0 + 18 * math.sin(t * 0.3 + ph)
        al = int(255 * a * (0.6 + 0.4 * math.sin(t * 0.8 + ph)))
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(230, 200, 150, al))
    im = im.convert("RGBA"); im.alpha_composite(lay)
    return im

# ---- 描画部品 ----
def txt(lay, xy, s, font, col, a=1.0, rise=0.0, anchor="mm", shadow=True, stroke=0):
    if a <= 0: return
    d = ImageDraw.Draw(lay); x, y = xy[0], xy[1] + 30 * (1 - rise)
    A = int(255 * a)
    if shadow:
        d.text((x + 4, y + 5), s, font=font, fill=(0, 0, 0, int(A * 0.7)), anchor=anchor)
    d.text((x, y), s, font=font, fill=col + (A,), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0, A))

def pop(lay, t, a, xy, s, font, col, out=None, dur=0.45):
    """t=a で下からふわっと出る。out の時刻で消える"""
    p = prog(t, a, dur); o = 1.0
    if out is not None: o = 1 - prog(t, out, 0.4)
    txt(lay, xy, s, font, col, a=p * o, rise=p)

def strike(lay, t, a, rect, col=RED, w=9, dur=0.35):
    p = prog(t, a, dur)
    if p <= 0: return
    d = ImageDraw.Draw(lay); x0, y, x1 = rect
    d.line([(x0, y), (x0 + (x1 - x0) * p, y)], fill=col + (255,), width=w)

def scene_alpha(t, a, b, fi=0.35, fo=0.35):
    return min(prog(t, a, fi), 1 - prog(t, b - fo, fo))

def header(lay, t, a):
    if a <= 0: return
    d = ImageDraw.Draw(lay)
    s = "なぜサピエンスだけが生き残ったのか"
    f = F(GM, 34)
    d.text((W / 2, 250), s, font=f, fill=DIM + (int(200 * a),), anchor="mm")
    d.line([(W / 2 - 60, 292), (W / 2 + 60, 292)], fill=GOLD + (int(160 * a),), width=2)

def caption(lay, t, i):
    """字幕（画面の文字と内容が違う行だけ）"""
    a = min(prog(t, T[i] - 0.1, 0.2), 1 - prog(t, T[i] + DUR[i] + 0.15, 0.2))
    if a <= 0: return
    s = LINES[i]; f = F(GB, 44)
    # 句読点で20字前後に折り返す
    rows, cur = [], ""
    for ch in s:
        cur += ch
        if (len(cur) >= 13 and ch in "、。？") or len(cur) >= 21:
            rows.append(cur); cur = ""
    if cur: rows.append(cur)
    d = ImageDraw.Draw(lay); lh = 64; y0 = 1400 - lh * (len(rows) - 1) / 2
    for k, r in enumerate(rows):
        d.text((W / 2, y0 + k * lh), r, font=f, fill=WHITE + (int(255 * a),), anchor="mm",
               stroke_width=6, stroke_fill=(0, 0, 0, int(220 * a)))

def bar(lay, x, y, wmax, h, frac, col, a, label, val):
    d = ImageDraw.Draw(lay); A = int(255 * a)
    d.rounded_rectangle([x, y, x + wmax, y + h], radius=h // 2, fill=(255, 255, 255, int(18 * a)))
    if frac > 0.02:
        d.rounded_rectangle([x, y, x + wmax * frac, y + h], radius=h // 2, fill=col + (A,))
    d.text((x - 24, y + h / 2), label, font=F(GB, 34), fill=col + (A,), anchor="rm")
    if val: d.text((x + wmax * frac + 20, y + h / 2), val, font=F(GM, 32), fill=col + (int(A * min(1, frac * 1.5)),), anchor="lm")

def person(d, cx, cy, s, col):
    d.ellipse([cx - s * 0.32, cy - s * 0.95, cx + s * 0.32, cy - s * 0.31], fill=col)
    d.rounded_rectangle([cx - s * 0.5, cy - s * 0.22, cx + s * 0.5, cy + s * 0.75], radius=int(s * 0.4), fill=col)

# ---- 場面 ----
def s1_title(lay, t):  # L1
    a0, a1 = 0.0, T[1] - 0.15
    sa = 1 - prog(t, a1 - 0.35, 0.35)
    if t > a1: return
    pop(lay, t, 0.15, (W / 2, 560), "なぜ、", F(SB, 84), DIM)
    pop(lay, t, at(0, 0.3), (W / 2, 700), "サピエンスだけが", F(SK, 112), WHITE)
    pop(lay, t, at(0, 1.5), (W / 2, 850), "生き残ったのか。", F(SK, 112), GOLD)
    names = ["ネアンデルタール人", "デニソワ人", "フローレス原人", "ホモ・サピエンス"]
    for k, n in enumerate(names):
        y = 1060 + k * 78; f = F(GB, 46)
        p = prog(t, at(0, 0.4) + k * 0.18, 0.4)
        fade = prog(t, at(0, 2.4), 0.6) if k < 3 else 0
        col = GOLD if k == 3 else WHITE
        al = p * (1 - 0.72 * fade) * sa
        txt(lay, (W / 2, y), n, f, col, a=al, rise=p)
        if k < 3:
            wdt = ImageDraw.Draw(lay).textlength(n, font=f)
            if fade > 0:
                strike(lay, t, at(0, 2.4) + k * 0.12, (W / 2 - wdt / 2 - 10, y + 4, W / 2 + wdt / 2 + 10), col=(140, 60, 52), w=5)
    # 全体のフェードアウトは最後に掛ける（lay を後で乗算）
    return sa

def s2_why(lay, t):  # L2
    a, b = T[1] - 0.15, T[2] - 0.2
    if not (a <= t <= b): return
    sa = scene_alpha(t, a, b)
    sub = Image.new("RGBA", (W, H))
    pop(sub, t, at(1, 0.0), (W / 2, 700), "頭が良かったから？", F(SK, 96), WHITE)
    pop(sub, t, at(1, 1.45), (W / 2, 900), "強かったから？", F(SK, 96), WHITE)
    pop(sub, t, at(1, 2.4), (W / 2, 1120), "── よく語られる「強さの物語」", F(GM, 40), DIM)
    return sub, sa

def s3_compare(lay, t):  # L3, L4
    a, b = T[2] - 0.2, T[4] - 0.2
    if not (a <= t <= b): return
    sa = scene_alpha(t, a, b); sub = Image.new("RGBA", (W, H))
    pop(sub, t, a + 0.1, (W / 2, 470), "ネアンデルタール人は", F(SK, 80), WHITE)
    pop(sub, t, a + 0.4, (W / 2, 575), "弱かったのか？", F(SK, 80), WHITE)
    X, BW = 400, 470
    # 脳の大きさ
    p1 = prog(t, at(2, 1.6), 1.0)
    txt(sub, (W / 2, 712), "脳の大きさ", F(GB, 42), DIM, a=prog(t, at(2, 1.2), 0.4))
    if t > at(2, 1.2):
        bar(sub, X, 780, BW, 46, 0.86 * p1, WHITE, 1, "サピエンス", "")
        bar(sub, X, 850, BW, 46, 0.95 * p1, GOLD, 1, "ネアンデルタール", "むしろ大きい？")
    # 体格・力
    p2 = prog(t, at(3, 0.3), 1.0)
    txt(sub, (W / 2, 982), "体格・力", F(GB, 42), DIM, a=prog(t, T[3] - 0.1, 0.4))
    if t > T[3] - 0.1:
        bar(sub, X, 1050, BW, 46, 0.70 * p2, WHITE, 1, "サピエンス", "")
        bar(sub, X, 1120, BW, 46, 0.95 * p2, GOLD, 1, "ネアンデルタール", "がっしり")
    txt(sub, (W - 70, 1205), "※傾向を示すイメージ・諸説あり", F(GM, 26), DIM, a=prog(t, at(2, 2), 0.5), anchor="rm", shadow=False)
    return sub, sa

def s4_not_strength(lay, t):  # L5
    a, b = T[4] - 0.2, T[5] - 0.25
    if not (a <= t <= b): return
    sa = scene_alpha(t, a, b); sub = Image.new("RGBA", (W, H))
    pop(sub, t, T[4], (W / 2, 640), "勝敗を分けたのは", F(SB, 72), DIM)
    f = F(SK, 130); s = "個体の強さ"
    pop(sub, t, at(4, 1.3), (W / 2, 830), s, f, WHITE)
    wdt = ImageDraw.Draw(sub).textlength(s, font=f)
    strike(sub, t, at(4, 2.7), (W / 2 - wdt / 2 - 20, 838, W / 2 + wdt / 2 + 20), w=12, dur=0.4)
    pop(sub, t, at(4, 3.0), (W / 2, 1030), "ではなかった？", F(SB, 72), GOLD)
    return sub, sa

NODES = [("母", -90, 1.0), ("祖母", -18, 2.9), ("仲間", 54, 4.6), ("仲間", 126, 5.2), ("仲間", 198, 5.8)]
CX, CY, R = W / 2, 860, 290
def s5_network(lay, t):  # L6, L7(前半)
    a, b = T[5] - 0.25, at(6, 3.9)
    if not (a <= t <= b): return
    sa = scene_alpha(t, a, b); sub = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(sub)
    weak = prog(t, at(6, 0.3), 0.5)  # 「誰かが弱っても」
    guard = prog(t, at(6, 1.9), 0.5)  # 「群れが子どもを守る」
    for k, (name, ang, nt) in enumerate(NODES):
        p = prog(t, at(5, nt), 0.5)
        if p <= 0: continue
        x = CX + R * math.cos(math.radians(ang)); y = CY + R * math.sin(math.radians(ang))
        dim = weak if k == 0 else 0
        col = tuple(int(c * (1 - dim) + g * dim) for c, g in zip(GOLD, (80, 80, 80)))
        lw = 4 + (6 * guard if k > 0 else 0)
        # 線（子どもに向かって伸びる）
        ex = x + (CX - x) * p * 0.72; ey = y + (CY - y) * p * 0.72
        d.line([(x, y), (ex, ey)], fill=col + (int(220 * p),), width=int(lw))
        # 仲間どうしの輪
        if k > 0:
            pa, aa = NODES[k - 1][1], ang
            px = CX + R * math.cos(math.radians(pa)); py = CY + R * math.sin(math.radians(pa))
            d.line([(px, py), (x, y)], fill=LINE + (int(90 * p * (0.5 + guard)),), width=3)
        rr = 74
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(20, 22, 26, int(240 * p)), outline=col + (int(255 * p),), width=5)
        d.text((x, y), name, font=F(GB, 44 if len(name) == 1 else 38), fill=col + (int(255 * p),), anchor="mm")
    # 最後の輪を閉じる
    if t > at(5, NODES[-1][2]):
        x0 = CX + R * math.cos(math.radians(NODES[-1][1])); y0 = CY + R * math.sin(math.radians(NODES[-1][1]))
        x1 = CX + R * math.cos(math.radians(NODES[0][1])); y1 = CY + R * math.sin(math.radians(NODES[0][1]))
        pp = prog(t, at(5, NODES[-1][2]), 0.5)
        d.line([(x0, y0), (x1, y1)], fill=LINE + (int(90 * pp * (0.5 + guard)),), width=3)
    # 子ども
    pc = prog(t, a + 0.1, 0.5); glow = 0.5 + 0.5 * math.sin(t * 3) if guard > 0 else 0
    rc = 96 + 8 * glow * guard
    d.ellipse([CX - rc, CY - rc, CX + rc, CY + rc], fill=(60, 46, 26, int(255 * pc)), outline=GOLD + (int(255 * pc),), width=6)
    d.text((CX, CY), "子ども", font=F(GB, 44), fill=WHITE + (int(255 * pc),), anchor="mm")
    pop(sub, t, at(5, 7.0), (W / 2, 1240), "みんなで、育てる。", F(SK, 76), GOLD, out=at(6, 0.1))
    pop(sub, t, at(6, 2.0), (W / 2, 1240), "群れが、守る。", F(SK, 76), GOLD)
    pop(sub, t, at(6, 0.4), (CX + 205, CY - R + 5), "← 弱っても", F(GB, 38), GREY)
    pop(sub, t, a + 0.1, (W / 2, 410), "サピエンスの子育て", F(SB, 64), WHITE)
    return sub, sa

def s6_chart(lay, t):  # L7(後半)
    a, b = at(6, 3.6), T[7] - 0.3
    if not (a <= t <= b): return
    sa = scene_alpha(t, a, b); sub = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(sub)
    pop(sub, t, a + 0.1, (W / 2, 450), "人口が、減りにくい。", F(SK, 86), GOLD)
    x0, x1, y0, y1 = 150, 960, 600, 1150  # グラフ領域
    pa = prog(t, a + 0.2, 0.4)
    d.line([(x0, y1), (x1, y1)], fill=DIM + (int(255 * pa),), width=3)
    d.line([(x0, y0), (x0, y1)], fill=DIM + (int(255 * pa),), width=3)
    d.text((x1, y1 + 40), "時間 →", font=F(GM, 32), fill=DIM + (int(255 * pa),), anchor="rm")
    d.text((x0 + 10, y0 - 34), "人口", font=F(GM, 32), fill=DIM + (int(255 * pa),), anchor="lm")
    p = prog(t, a + 0.4, 2.0)
    N = 120
    def series(f):
        pts = []
        for i in range(int(N * p) + 1):
            u = i / N; pts.append((x0 + (x1 - x0) * u, y1 - (y1 - y0) * f(u)))
        return pts
    random.seed(4)
    wig = [random.uniform(-1, 1) for _ in range(N + 1)]
    sap = series(lambda u: 0.42 + 0.30 * u + 0.05 * math.sin(u * 17) + 0.012 * wig[int(u * N)])
    nea = series(lambda u: 0.55 - 0.18 * u ** 1.4 * 2.2 * (u > 0) + 0.06 * math.sin(u * 13 + 1) + 0.012 * wig[int(u * N)])
    nea = [(x, min(y, y1 - 8)) for x, y in nea]
    if len(nea) > 1: d.line(nea, fill=GREY + (230,), width=7, joint="curve")
    if len(sap) > 1: d.line(sap, fill=GOLD + (255,), width=9, joint="curve")
    if p > 0.97:
        la = prog(t, a + 2.4, 0.4)
        d.text((sap[-1][0] - 10, sap[-1][1] - 75), "サピエンス", font=F(GB, 36), fill=GOLD + (int(255 * la),), anchor="rm")
        d.text((nea[-1][0] - 10, nea[-1][1] + 44), "ネアンデルタール人", font=F(GB, 36), fill=GREY + (int(255 * la),), anchor="rm")
    d.text((x1, y1 + 90), "※考え方を示すイメージ図", font=F(GM, 26), fill=DIM + (int(255 * pa),), anchor="rm")
    return sub, sa

def s7_finale(lay, t):  # L8, L9
    a, b = T[7] - 0.3, T[9] - 0.3
    if not (a <= t <= b): return
    sa = scene_alpha(t, a, b, fi=0.5); sub = Image.new("RGBA", (W, H))
    pop(sub, t, T[7], (W / 2, 720), "勝ったのではない。", F(SK, 104), WHITE, dur=0.6)
    pop(sub, t, T[8], (W / 2, 920), "減らなかっただけ、", F(SK, 112), GOLD, dur=0.6)
    pop(sub, t, at(8, 1.3), (W / 2, 1070), "かもしれない。", F(SB, 76), WHITE, dur=0.6)
    return sub, sa

def s8_end(lay, t):  # L10 + 余韻
    a, b = T[9] - 0.3, TOTAL + 1
    if t < a: return
    sa = min(prog(t, a, 0.5), 1 - prog(t, TOTAL - 0.8, 0.8)); sub = Image.new("RGBA", (W, H))
    f = F(SK, 104); s = "強さの物語"
    pop(sub, t, at(9, 0.1), (W / 2, 720), "それは、", F(SB, 64), DIM)
    pop(sub, t, at(9, 0.7), (W / 2, 860), s, f, WHITE)
    wdt = ImageDraw.Draw(sub).textlength(s, font=f)
    strike(sub, t, at(9, 2.3), (W / 2 - wdt / 2 - 20, 868, W / 2 + wdt / 2 + 20), w=11)
    pop(sub, t, at(9, 2.6), (W / 2, 1020), "ではなく", F(SB, 60), DIM)
    pop(sub, t, at(9, 3.4), (W / 2, 1190), "続けやすさの物語", F(SK, 118), GOLD, dur=0.7)
    return sub, sa

SCENES = [s2_why, s3_compare, s4_not_strength, s5_network, s6_chart, s7_finale, s8_end]

def frame(t):
    im = base_frame(t)
    # 場面1
    lay = Image.new("RGBA", (W, H)); sa = s1_title(lay, t)
    if sa is not None and sa > 0:
        if sa < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * sa)))
        im.alpha_composite(lay)
    for fn in SCENES:
        r = fn(None, t)
        if r is None: continue
        sub, sa = r
        if sa <= 0: continue
        if sa < 1: sub.putalpha(sub.getchannel("A").point(lambda v, s=sa: int(v * s)))
        im.alpha_composite(sub)
    # 見出しと字幕
    top = Image.new("RGBA", (W, H))
    header(top, t, min(prog(t, T[1] - 0.2, 0.5), 1 - prog(t, T[7] - 0.6, 0.4)))
    for i in (2, 3, 5, 6): caption(top, t, i)
    im.alpha_composite(top)
    # 冒頭と最後のフェード
    k = min(prog(t, 0, 0.4), 1 - prog(t, TOTAL - 0.4, 0.4))
    if k < 1:
        im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, k)
    return im.convert("RGB")

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        for s in sys.argv[2].split(","):
            frame(float(s)).save(f"prev_{float(s):05.1f}.png")
        print(json.dumps({"T": [round(x, 2) for x in T], "TOTAL": round(TOTAL, 2)}))
        sys.exit()
    n = int(TOTAL * FPS)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
        if i % 150 == 0: print(f"{i}/{n}", flush=True)
    p.stdin.close(); p.wait()
    json.dump({"T": T, "DUR": DUR, "TOTAL": TOTAL}, open(OUT + ".timing.json", "w"))
