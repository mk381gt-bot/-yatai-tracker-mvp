"""日本は本当に「輸出大国」だったのか ロング版（1920x1080, 30fps）。
コードで描く図表・文字＋Canva画像（img/1.png〜7.png、タイトル img/title.png）＋掛け合い字幕。
使い方: python3 render.py timing            → timing.json
        python3 render.py --preview 10,200  → prev_*.png
        python3 render.py --part k/n        → parts/part_k.mp4（n分割の k 番目）
"""
import math, subprocess, sys, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
NF = "/usr/share/fonts/opentype/noto/"
SB, SK, GB, GM = NF + "NotoSerifCJK-Bold.ttc", NF + "NotoSerifCJK-Black.ttc", NF + "NotoSansCJK-Bold.ttc", NF + "NotoSansCJK-Medium.ttc"
_fc = {}
def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s, index=0)
    return _fc[(p, s)]
WHITE = (240, 236, 226); GOLD = (232, 192, 116); DIM = (130, 136, 140)
RED = (205, 80, 64); BLUE = (120, 165, 210); PINK = (236, 160, 170); GREEN = (140, 190, 150)
LINE = (170, 155, 125)
SPK = {"M": ("ミーピー", GOLD), "Y": ("ユイ", PINK)}

# ---------- 台本とナレーションの時刻 ----------
LN = json.load(open("lines.json")); N = len(LN)
DUR = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
       "-of", "csv=p=0", f"vo/{i:03d}.mp3"]).decode()) for i in range(1, N + 1)]
CHAP_START = {16: ("第1章", "問いを立てる"), 29: ("第2章", "「輸出大国」というイメージは\nどう生まれたか"),
              50: ("第3章", "数字で見る日本\n輸出は何割か"), 85: ("第4章", "よくある反論\n「それでも輸出が日本を動かしている」"),
              107: ("第5章", "内需が冷えると、\n何が起きるか"), 137: ("第6章", "数字と体感のズレ"),
              155: ("第7章", "消費税と\nコロナ前の弱さ"), 177: ("第8章", "コロナが見せたもの"),
              191: ("第9章", "では、何を見ればいいのか"), 214: ("おわりに", "「輸出大国」の奥にあるもの")}
TITLE_AT = 16                       # 16行目の前にタイトル→第1章
EXTRA = {12: 0.8, 25: 1.0, 54: 1.2, 56: 1.0, 60: 1.4, 66: 1.2, 69: 1.0, 94: 1.0, 101: 1.2, 120: 0.8, 132: 1.0,
         147: 1.2, 152: 1.4, 158: 1.2, 172: 1.0, 185: 1.0, 196: 1.0, 203: 1.4, 211: 1.0, 221: 1.0,
         228: 1.6, 230: 1.4, 231: 1.0, 232: 1.2}
T = []; CHT = {}; t = 2.0; TITLE_T = None
for i in range(1, N + 1):
    if i > 1:
        prev = LN[i - 2]
        t += 0.32 if prev["sp"] != LN[i - 1]["sp"] else 0.5
    if i == TITLE_AT:
        t += 0.6; TITLE_T = t; t += 6.0
    if i in CHAP_START:
        t += 0.4; CHT[i] = t; t += 4.6
    t += EXTRA.get(i, 0)
    T.append(t); t += DUR[i - 1]
TOTAL = t + 9.0
def L(i, x=0.0): return T[i - 1] + x
def E(i): return T[i - 1] + DUR[i - 1]

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def prog(t, a, d=0.5): return ease((t - a) / d)
def win(t, a, b, fi=0.5, fo=0.5): return min(prog(t, a, fi), 1 - prog(t, b - fo, fo))

# ---------- 背景 ----------
def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    top = np.array([14, 20, 30]); bot = np.array([28, 22, 18])
    base = top * (1 - y[..., None]) + bot * y[..., None]
    r = np.sqrt((x * 0.8) ** 2 + ((y - 0.45) * 1.4) ** 2)
    glow = np.clip(1 - r, 0, 1)[..., None] ** 2 * np.array([34, 28, 20])
    vig = np.clip(1.15 - 0.55 * r, 0, 1)[..., None]
    return np.clip((base + glow) * vig, 0, 255)
_bg = make_bg(); rng = np.random.default_rng(3)
BGS = [Image.fromarray(np.clip(_bg + rng.normal(0, 4.0, (H, W, 1)), 0, 255).astype(np.uint8)).convert("RGBA") for _ in range(4)]
def code_bg(t): return BGS[int(t * 10) % 4].copy()

IMGS = {}
def img(k):
    if k not in IMGS:
        p = f"img/{k}.png"
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            s = max(W * 1.12 / im.width, H * 1.12 / im.height)
            IMGS[k] = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        else:
            IMGS[k] = Image.new("RGB", (int(W * 1.12), int(H * 1.12)), (40, 40, 44))
    return IMGS[k]
SHADE = {}
def shade(kind):
    if kind not in SHADE:
        yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(0, 1, W)[None, :]
        if kind == "bottom": m = np.clip((yy - 0.55) / 0.45, 0, 1) * 190 + 0 * xx + 30
        elif kind == "left": m = np.clip((0.6 - xx) / 0.6, 0, 1) * 170 + np.clip((yy - 0.7) / 0.3, 0, 1) * 160 + 20
        elif kind == "dark": m = 120 + 0 * xx + np.clip((yy - 0.7) / 0.3, 0, 1) * 100
        else: m = np.clip((0.35 - yy) / 0.35, 0, 1) * 170 + np.clip((yy - 0.7) / 0.3, 0, 1) * 160 + 0 * xx + 20
        a = Image.fromarray(np.clip(m, 0, 230).astype(np.uint8))
        s = Image.new("RGBA", (W, H), (6, 8, 12, 255)); s.putalpha(a); SHADE[kind] = s
    return SHADE[kind]
def photo(k, t, a, b, zoom_in=True, pan=0.0, sh="bottom"):
    im = img(k); u = max(0.0, min(1.0, (t - a) / max(1, b - a)))
    z = 1.0 + 0.08 * (u if zoom_in else 1 - u)
    cw, ch = W * 1.12 / z, H * 1.12 / z
    cx = im.width / 2 + pan * (u - 0.5) * (im.width - cw); cy = im.height / 2
    cw, ch = min(cw, im.width), min(ch, im.height)
    cx = min(max(cx, cw / 2), im.width - cw / 2); cy = min(max(cy, ch / 2), im.height - ch / 2)
    box = (max(0, cx - cw / 2), max(0, cy - ch / 2), min(im.width, cx + cw / 2), min(im.height, cy + ch / 2))
    fr = im.resize((W, H), Image.BILINEAR, box=box).convert("RGBA")
    fr.alpha_composite(shade(sh)); return fr

# ---------- 描画部品 ----------
def lay(): return Image.new("RGBA", (W, H))
def mul_alpha(im, a):
    if a < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im
def tw(s, f): return ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(s, font=f)
def txt(s, xy, text, font, col, a=1.0, rise=1.0, anchor="mm", shadow=True):
    if a <= 0: return
    d = ImageDraw.Draw(s); x, y = xy[0], xy[1] + 24 * (1 - rise); A = int(255 * a)
    if shadow: d.text((x + 3, y + 4), text, font=font, fill=(0, 0, 0, int(A * 0.7)), anchor=anchor)
    d.text((x, y), text, font=font, fill=col + (A,), anchor=anchor)
def pop(s, t, a, xy, text, font, col, out=None, dur=0.45, anchor="mm", alpha=1.0):
    p = prog(t, a, dur); o = 1 - prog(t, out, 0.4) if out is not None else 1
    txt(s, xy, text, font, col, a=p * o * alpha, rise=p, anchor=anchor)
def strike(s, t, a, cx, y, text, f, col=RED, w=10):
    p = prog(t, a, 0.35)
    if p > 0:
        ww = tw(text, f); x0 = cx - ww / 2 - 16
        ImageDraw.Draw(s).line([(x0, y), (x0 + (ww + 32) * p, y)], fill=col + (255,), width=w)
def box(s, rect, label, font, col, a, fill=(20, 24, 30), lw=4):
    if a <= 0: return
    d = ImageDraw.Draw(s); A = int(255 * a)
    d.rounded_rectangle(rect, radius=18, outline=col + (A,), width=lw, fill=fill + (int(225 * a),))
    if label:
        d.multiline_text(((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2), label, font=font, fill=col + (A,), anchor="mm", align="center", spacing=10)
def popbox(s, t, a, rect, label, font, col, out=None, fill=(20, 24, 30)):
    p = prog(t, a, 0.45); o = 1 - prog(t, out, 0.4) if out is not None else 1
    dy = 20 * (1 - p); box(s, [rect[0], rect[1] + dy, rect[2], rect[3] + dy], label, font, col, p * o, fill)
def arrow(s, t, a, p0, p1, col=LINE, w=6, dur=0.5, alpha=1.0):
    p = prog(t, a, dur) * alpha
    if p <= 0: return
    d = ImageDraw.Draw(s); x = p0[0] + (p1[0] - p0[0]) * prog(t, a, dur); y = p0[1] + (p1[1] - p0[1]) * prog(t, a, dur)
    d.line([p0, (x, y)], fill=col + (int(255 * p),), width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]); hs = 22
    if prog(t, a, dur) > 0.9:
        d.polygon([(x, y), (x - hs * math.cos(ang - 0.45), y - hs * math.sin(ang - 0.45)),
                   (x - hs * math.cos(ang + 0.45), y - hs * math.sin(ang + 0.45))], fill=col + (int(255 * p),))
def note(s, text, a=1.0, xy=None):
    txt(s, (W - 60, 54), text, F(GM, 26), DIM, a=a, anchor="rm", shadow=False)
def hbar(s, x, y, wmax, h, frac, col, label, val, lf=None, a=1.0):
    d = ImageDraw.Draw(s); A = int(255 * a)
    d.rounded_rectangle([x, y, x + wmax, y + h], radius=h // 2, fill=(255, 255, 255, int(16 * a)))
    if frac > 0.01: d.rounded_rectangle([x, y, x + max(h, wmax * frac), y + h], radius=h // 2, fill=col + (A,))
    d.text((x - 30, y + h / 2), label, font=lf or F(GB, 40), fill=col + (A,), anchor="rm")
    if val and frac > 0.05: d.text((x + wmax * frac + 24, y + h / 2), val, font=F(GB, 38), fill=col + (A,), anchor="lm")
def heading(s, t, a, text, col=WHITE, y=150, out=None, size=60):
    pop(s, t, a, (W / 2, y), text, F(SK, size), col, out=out)

# ---------- 場面（開始・終了・描画） ----------
SC = []
def scene(a, b, bg=None):
    def deco(fn): SC.append((a, b, bg, fn)); return fn
    return deco
def P(k, sh="bottom", zoom_in=True, pan=0.0): return ("photo", k, sh, zoom_in, pan)

# オープニング
@scene(0.0, L(12) - 0.4, P(1, "left"))
def s_open(s, t):
    names = ["トヨタ", "ソニー", "ホンダ", "任天堂"]
    for j, n in enumerate(names):
        pop(s, t, L(1, 0.1 + j * 0.65), (180, 230 + j * 92), n, F(SK, 66), WHITE, out=L(3), anchor="lm")
    pop(s, t, L(4, 4.2), (180, 330), "「日本は海外で", F(SK, 70), WHITE, out=L(6) - 0.3, anchor="lm")
    pop(s, t, L(4, 4.8), (180, 430), "　稼いでいる国だ」", F(SK, 70), GOLD, out=L(6) - 0.3, anchor="lm")
    for j, (li, w) in enumerate([(6, "毎朝の喫茶店"), (8, "町のクリニック"), (10, "介護士さん")]):
        pop(s, t, L(li, 1.0 if li == 6 else 0.2), (180, 260 + j * 150), w, F(SK, 64), WHITE, anchor="lm")
        pop(s, t, L(li + 1, 0.1), (180 + tw(w, F(SK, 64)) + 40, 268 + j * 150), "→ 輸出していない", F(GB, 44), GOLD, anchor="lm")

@scene(L(12) - 0.4, L(14) - 0.3)
def s_noexport(s, t):
    for j in range(3):
        pop(s, t, L(12, -0.2 + j * 0.35), (W / 2 + (j - 1) * 40, 260 + j * 120), "輸出をしていない", F(SK, 80), (DIM, DIM, WHITE)[j])
    pop(s, t, L(12, 1.6), (W / 2, 690), "でも、私たちの暮らしを支えている", F(SK, 66), GOLD)

@scene(L(14) - 0.3, TITLE_T, P(1, "dark", zoom_in=False))
def s_theme(s, t):
    pop(s, t, L(14, 0.3), (W / 2, 420), "「輸出大国」という言葉を", F(SK, 70), WHITE)
    pop(s, t, L(14, 2.6), (W / 2, 540), "少し静かに、考えてみる", F(SK, 70), GOLD)

@scene(TITLE_T, CHT[16])
def s_title(s, t):
    if os.path.exists("img/title.png"):
        ti = img("title").resize((W, H)).convert("RGBA") if False else TITLE
        s.alpha_composite(mul_alpha(ti.copy(), prog(t, TITLE_T, 1.2)))
    else:
        pop(s, t, TITLE_T + 0.3, (W / 2, 470), "日本は本当に「輸出大国」だったのか", F(SK, 86), WHITE, dur=1.0)
        pop(s, t, TITLE_T + 1.2, (W / 2, 610), "数字と体感のズレを、静かに考える", F(SB, 46), GOLD, dur=1.0)
TITLE = Image.open("img/title.png").convert("RGBA").resize((W, H), Image.LANCZOS) if os.path.exists("img/title.png") else None

def chapter_card(i):
    no, name = CHAP_START[i]; a = CHT[i]
    @scene(a, a + 4.6)
    def _c(s, t):
        p = prog(t, a + 0.2, 0.6)
        pop(s, t, a + 0.2, (W / 2, 380), no, F(SB, 58), GOLD, dur=0.6)
        d = ImageDraw.Draw(s); wl = 300 * prog(t, a + 0.5, 0.8)
        d.line([(W / 2 - wl, 445), (W / 2 + wl, 445)], fill=GOLD + (int(200 * p),), width=3)
        lines = name.split("\n")
        for k, ln in enumerate(lines):
            pop(s, t, a + 0.7 + 0.2 * k, (W / 2, 545 + k * 105 - (len(lines) - 1) * 30), ln, F(SK, 84 if len(ln) < 16 else 64), WHITE, dur=0.6)
for i in CHAP_START: chapter_card(i)

# 第1章
@scene(L(16) - 0.2, L(25) - 0.4)
def s_ch1(s, t):
    ws = [("ものづくり大国", 0.3), ("技術立国", 1.6), ("輸出大国", 3.0)]
    o1 = L(18) - 0.2
    for j, (w, x) in enumerate(ws):
        pop(s, t, L(17, x), (W / 2 + (j - 1) * 520, 420), w, F(SK, 72), GOLD if j == 2 else WHITE, out=o1)
    pop(s, t, L(17, 5.0), (W / 2, 600), "── まるで空気のように", F(SB, 48), DIM, out=o1)
    # 加工貿易
    heading(s, t, L(18, 0.5), "加工貿易の国", out=L(20) - 0.3)
    xs = [W / 2 - 560, W / 2, W / 2 + 560]
    for j, (w, x) in enumerate([("資源を輸入", 1.4), ("加工する", 2.6), ("製品を輸出", 3.6)]):
        popbox(s, t, L(19, x), [xs[j] - 210, 420, xs[j] + 210, 560], w, F(GB, 50), GOLD if j == 2 else WHITE, out=L(20) - 0.3)
        if j: arrow(s, t, L(19, x - 0.3), (xs[j - 1] + 220, 490), (xs[j] - 220, 490), alpha=1 - prog(t, L(20) - 0.3, 0.4))
    # 世界を走る日本の製品
    items = [("車", "世界中の道路を", L(20, 3.0)), ("ヘッドフォン", "海外の若者の耳に", L(20, 5.5)),
             ("ゲーム", "言葉を超えて子どもたちに", L(21, 0.4)), ("バイク", "アジアの路地を", L(21, 4.0))]
    for j, (w, d2, at_) in enumerate(items):
        cx = 300 + j * 440
        popbox(s, t, at_, [cx - 200, 380, cx + 200, 640], "", F(GB, 40), GOLD, out=L(24) - 0.3)
        pop(s, t, at_ + 0.1, (cx, 470), w, F(SK, 56), WHITE, out=L(24) - 0.3)
        pop(s, t, at_ + 0.3, (cx, 560), d2, F(GM, 30), DIM, out=L(24) - 0.3)
    pop(s, t, L(23, 0.3), (W / 2, 790), "誇ってよい事実", F(SK, 60), GOLD, out=L(24) - 0.3)
    pop(s, t, L(24, 0.3), (W / 2, 520), "少しだけ、立ち止まってみる", F(SK, 72), WHITE)

@scene(L(25) - 0.4, CHT[29])
def s_q1(s, t):
    pop(s, t, L(25, 0.2), (W / 2, 330), "「輸出大国」という言葉は", F(SK, 70), WHITE, dur=0.6)
    pop(s, t, L(25, 1.8), (W / 2, 450), "日本経済のどこを、照らしていたのか", F(SK, 76), GOLD, dur=0.6)
    pop(s, t, L(26, 0.3), (W / 2, 640), "光が当たらなかった場所に、何があったのか", F(SB, 54), DIM, dur=0.6)

# 第2章
@scene(L(29) - 0.3, L(30, 3.5), P(2, "bottom"))
def s_port(s, t):
    pop(s, t, L(30, 0.3), (140, 180), "戦後の高度経済成長", F(SK, 66), WHITE, anchor="lm")
TL1 = [("1950年代", "繊維"), ("60年代", "鉄鋼・造船"), ("70年代", "家電・自動車"), ("80年代", "半導体")]
@scene(L(30, 3.5), L(32) - 0.3)
def s_tl1(s, t):
    heading(s, t, L(30, 3.6), "輸出の主役は入れ替わっていった")
    d = ImageDraw.Draw(s); p = prog(t, L(30, 3.8), 1.2)
    d.line([(220, 560), (220 + 1480 * p, 560)], fill=LINE + (220,), width=5)
    for j, (y, w) in enumerate(TL1):
        x = 360 + j * 400; at_ = L(30, 4.0 + j * 1.3)
        pq = prog(t, at_, 0.4)
        if pq > 0: d.ellipse([x - 14, 546, x + 14, 574], fill=GOLD + (int(255 * pq),))
        pop(s, t, at_, (x, 480), y, F(GB, 40), DIM)
        pop(s, t, at_ + 0.2, (x, 660), w, F(SK, 56), GOLD if j == 3 else WHITE)
    note(s, "※おおまかな流れ", prog(t, L(30, 4), 0.5))
@scene(L(32) - 0.3, L(35) - 0.3)
def s_book(s, t):
    pop(s, t, L(32, 0.2), (W / 2, 260), "1979年", F(SB, 56), DIM)
    popbox(s, t, L(32, 2.0), [W / 2 - 430, 330, W / 2 + 430, 560], "『ジャパン・アズ・ナンバーワン』", F(SK, 58), GOLD, fill=(40, 32, 22))
    pop(s, t, L(32, 3.0), (W / 2, 620), "エズラ・ヴォーゲル（アメリカの社会学者）", F(GB, 38), WHITE)
    pop(s, t, L(34, 0.4), (W / 2, 760), "日本の仕組みを「学ぶべきお手本」として描いた", F(SB, 44), WHITE)
@scene(L(35) - 0.3, L(40) - 0.3)
def s_friction(s, t):
    heading(s, t, L(35, 0.2), "1980年代", col=DIM, y=150, size=52)
    pop(s, t, L(35, 1.4), (W / 2, 300), "日本の製造業が世界市場を席巻", F(SK, 64), WHITE, out=L(38) - 0.3)
    pop(s, t, L(35, 4.0), (W / 2 - 300, 460), "貿易黒字", F(SK, 70), GOLD, out=L(38) - 0.3)
    arrow(s, t, L(35, 5.5), (W / 2 - 80, 460), (W / 2 + 80, 460), alpha=1 - prog(t, L(38) - 0.3, 0.4))
    pop(s, t, L(35, 6.0), (W / 2 + 300, 460), "「不公平だ」", F(SK, 70), RED, out=L(38) - 0.3)
    pop(s, t, L(36, 0.2), (W / 2, 640), "貿易摩擦", F(SK, 96), WHITE, out=L(38) - 0.3)
    pop(s, t, L(38, 0.2), (W / 2, 300), "1985年　プラザ合意", F(SK, 72), WHITE)
    pop(s, t, L(38, 3.0), (W / 2, 470), "急激な円高へ", F(SK, 90), GOLD)
    pop(s, t, L(39, 0.4), (W / 2, 640), "輸出には不利な環境", F(SB, 52), DIM)
@scene(L(40) - 0.3, L(43) - 0.3, P(2, "left", zoom_in=False))
def s_port2(s, t):
    pop(s, t, L(40, 0.6), (140, 300), "コストを削り", F(SK, 60), WHITE, anchor="lm")
    pop(s, t, L(40, 2.4), (140, 400), "工場を海外へ", F(SK, 60), WHITE, anchor="lm")
    pop(s, t, L(41, 0.4), (140, 560), "「日本は輸出で勝つ国だ」", F(SK, 68), GOLD, anchor="lm")
@scene(L(43) - 0.3, CHT[50])
def s_memory(s, t):
    pop(s, t, L(43, 0.1), (W / 2, 200), "その記憶は、強く残った", F(SK, 64), WHITE, out=L(47) - 0.3)
    for j, (w, at_) in enumerate([("バブル崩壊", L(44, 0.3)), ("失われた十年", L(44, 1.8))]):
        pop(s, t, at_, (W / 2 + (j * 2 - 1) * 360, 360), w, F(SB, 54), DIM, out=L(47) - 0.3)
    pop(s, t, L(44, 4.5), (W / 2, 520), "「ものづくりで稼ぐ国」", F(SK, 76), GOLD, out=L(47) - 0.3)
    pop(s, t, L(45, 1.5), (W / 2, 670), "「世界に打って出る国」", F(SK, 76), GOLD, out=L(47) - 0.3)
    for j, w in enumerate(["トヨタがある", "ソニーがある", "任天堂がある"]):
        pop(s, t, L(47, 2.2 + j * 1.0), (W / 2 + (j - 1) * 480, 380), w, F(SK, 58), WHITE, out=L(48) - 0.3)
    pop(s, t, L(47, 6.0), (W / 2, 560), "── 安心のよりどころ", F(SB, 52), GOLD, out=L(48) - 0.3)
    pop(s, t, L(48, 0.3), (W / 2, 470), "そのイメージは、日本経済の", F(SK, 66), WHITE)
    pop(s, t, L(48, 1.5), (W / 2, 590), "どのくらいを映していたのか", F(SK, 76), GOLD)

# 第3章
@scene(L(50) - 0.2, L(53, 1.2))
def s_q3(s, t):
    pop(s, t, L(50, 0.3), (W / 2, 380), "輸出は日本のGDPの何割？", F(SK, 90), WHITE, dur=0.6)
    pop(s, t, L(52, 1.6), (W / 2, 580), "半分くらい？", F(SK, 80), PINK)
def pie(s, cx, cy, r, frac, p, a=1.0):
    d = ImageDraw.Draw(s); A = int(255 * a)
    d.pieslice([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * p, fill=(70, 74, 80, A))
    if p > frac: pass
    d.pieslice([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * min(p, frac), fill=GOLD + (A,))
@scene(L(53, 1.2), L(55, 4.0))
def s_pie(s, t):
    p = prog(t, L(53, 1.6), 1.6)
    pie(s, 640, 540, 300, 0.2, p)
    pop(s, t, L(53, 3.0), (1120, 420), "輸出　約2割", F(SK, 80), GOLD, anchor="lm")
    pop(s, t, L(53, 3.8), (1120, 560), "国内の経済活動　約8割", F(SK, 60), WHITE, anchor="lm")
    note(s, "※近年の概数。時期により変動", prog(t, L(53, 3), 0.5))
EXP = [(1980, 13), (1985, 14), (1990, 10), (1995, 9), (2000, 11), (2005, 14), (2010, 15), (2015, 17.5), (2019, 17.5), (2020, 15.5), (2022, 21.5), (2023, 22)]
@scene(L(55, 4.0), L(59) - 0.3)
def s_line(s, t):
    heading(s, t, L(55, 4.1), "輸出の対GDP比の推移", y=140)
    x0, x1, y0, y1 = 300, 1640, 260, 820; d = ImageDraw.Draw(s); pa = prog(t, L(55, 4.2), 0.4); A = int(255 * pa)
    d.line([(x0, y1), (x1, y1)], fill=DIM + (A,), width=3)
    for v in (10, 20):
        yy = y1 - (y1 - y0) * v / 25; d.line([(x0, yy), (x1, yy)], fill=DIM + (int(70 * pa),), width=1)
        d.text((x0 - 20, yy), f"{v}%", font=F(GM, 30), fill=DIM + (A,), anchor="rm")
    X = lambda yr: x0 + (x1 - x0) * (yr - 1980) / 43
    for yr in (1980, 1990, 2000, 2010, 2020):
        d.text((X(yr), y1 + 34), f"{yr}", font=F(GM, 30), fill=DIM + (A,), anchor="mm")
    u = prog(t, L(55, 4.4), 5.0); pts = []
    for k in range(len(EXP) - 1):
        (ya, va), (yb, vb) = EXP[k], EXP[k + 1]
        for q in range(11):
            yr = ya + (yb - ya) * q / 10
            if (yr - 1980) / 43 <= u: pts.append((X(yr), y1 - (y1 - y0) * (va + (vb - va) * q / 10) / 25))
    if len(pts) > 1: d.line(pts, fill=GOLD + (255,), width=8, joint="curve")
    pb = prog(t, L(55, 0.0) + 5, 0.5)
    pop(s, t, L(56, 0.0), (X(1987), y0 + 60), "「輸出大国」と呼ばれた頃", F(GB, 34), WHITE)
    pop(s, t, L(56, 0.4), (X(2019), y0 + 40), "最近のほうが高い", F(GB, 34), GOLD)
    note(s, "※財・サービスの輸出の対GDP比、概数（世界銀行などの統計をもとにしたイメージ）", pa)
CTY = [("ドイツ", 0.47, "約4〜5割"), ("韓国", 0.44, "約4割"), ("中国", 0.21, "約2割"), ("日本", 0.21, "約2割"), ("アメリカ", 0.12, "約1割")]
@scene(L(59) - 0.3, L(64) - 0.3)
def s_cty(s, t):
    heading(s, t, L(59, 0.2), "輸出の対GDP比（主要国）", y=150)
    for j, (n, v, lab) in enumerate(CTY):
        p = prog(t, L(60, 0.3 + j * 0.6), 1.0)
        if p > 0: hbar(s, 560, 290 + j * 110, 1000, 62, v * 1.7 * p, GOLD if n == "日本" else WHITE, n, lab if p > 0.8 else "", a=min(1, p * 3))
    pop(s, t, L(62, 2.5), (W / 2, 880), "金額で見れば上位の輸出国。でも割合で見れば「一部」", F(SB, 44), GOLD)
    note(s, "※年により変動する概数", prog(t, L(60), 0.5), xy=(W - 90, 960))
GDPC = [("個人消費", 0.54, GOLD), ("企業・住宅の投資", 0.21, BLUE), ("政府の支出", 0.26, GREEN)]
@scene(L(64) - 0.3, L(67) - 0.3)
def s_gdp(s, t):
    heading(s, t, L(64, 0.3), "残りの8割は、何でできているのか")
    x = 240; tot = 1440
    for j, (n, v, c) in enumerate(GDPC):
        p = prog(t, L(65, 1.0 + j * 0.9), 0.8); w = tot * v / 1.01 * p
        if p > 0:
            d = ImageDraw.Draw(s); d.rectangle([x, 380, x + w, 540], fill=c + (int(255 * min(1, p * 2)),))
            pop(s, t, L(65, 1.4 + j * 0.9), (x + tot * v / 1.01 / 2, 600), n, F(GB, 38), c)
            pop(s, t, L(65, 1.6 + j * 0.9), (x + tot * v / 1.01 / 2, 460), ("5割強", "約2割", "約2.5割")[j], F(SK, 52), (20, 20, 24))
        x += tot * v / 1.01
    pop(s, t, L(65, 4.5), (W / 2, 760), "輸出（約2割）から輸入（約2割）を差し引くと、ほぼ差し引きゼロ前後", F(GM, 36), DIM)
    pop(s, t, L(66, 0.3), (W / 2, 260), "コーヒー一杯、散髪一回が、一番大きな柱", F(SK, 56), PINK)
    note(s, "※GDPの支出側の内訳、近年の概数", prog(t, L(65), 0.5))
def person(d, cx, cy, col, a):
    A = int(255 * a); d.ellipse([cx - 22, cy - 80, cx + 22, cy - 36], fill=col + (A,))
    d.rounded_rectangle([cx - 36, cy - 28, cx + 36, cy + 70], radius=24, fill=col + (A,))
@scene(L(67) - 0.3, L(73) - 0.3)
def s_people(s, t):
    d = ImageDraw.Draw(s)
    o = 1 - prog(t, L(69) - 0.3, 0.4)
    pop(s, t, L(68, 0.3), (W / 2, 180), "企業の99%以上は中小企業", F(SK, 62), WHITE, out=L(69) - 0.3)
    for j in range(10):
        p = prog(t, L(68, 0.5 + j * 0.08), 0.3) * o
        c = GOLD if (j < 7 and t > L(68, 3.0) + j * 0.15) else DIM
        if p > 0: person(d, 420 + j * 120, 520, c, p)
    pop(s, t, L(68, 3.5), (W / 2, 740), "働く人の約7割は、中小企業で働いている", F(SK, 58), GOLD, out=L(69) - 0.3)
    heading(s, t, L(69, 0.2), "働く人を産業で見ると", y=180)
    p1 = prog(t, L(69, 1.5), 1.0); p2 = prog(t, L(71, 0.2), 1.0)
    if t > L(69, 0.2):
        hbar(s, 640, 400, 1000, 80, 0.72 * p1, GOLD, "サービス業", "約7割", a=prog(t, L(69, 0.3), 0.4))
        pop(s, t, L(69, 3.0), (640, 530), "飲食・小売・医療・介護・物流・教育…", F(GM, 34), DIM, anchor="lm")
        hbar(s, 640, 640, 1000, 80, 0.16 * p2, WHITE, "製造業", "約6人に1人", a=prog(t, L(70, 0), 0.4))
    note(s, "※中小企業白書・労働力調査などをもとにした概数", prog(t, L(68), 0.5))
@scene(L(73) - 0.3, L(75) - 0.3)
def s_body(s, t):
    pop(s, t, L(73, 0.3), (W / 2, 300), "輸出は重要。雇用・税収・関連産業を支える", F(SB, 50), WHITE)
    pop(s, t, L(74, 0.3), (W / 2, 480), "でも、日本経済の「胴体」を支えていたのは", F(SK, 60), WHITE)
    pop(s, t, L(74, 3.0), (W / 2, 620), "もっと地味な営み", F(SK, 92), GOLD)
@scene(L(75) - 0.3, L(80) - 0.3, P(3, "bottom", pan=0.6))
def s_street(s, t):
    for j, (li, w) in enumerate([(75, "定食屋の朝"), (76, "スーパーの鮮魚コーナー"), (77, "道路工事・介護の夜勤・靴の修理・美容室")]):
        pop(s, t, L(li, 0.2), (140, 200 + j * 90), w, F(SK, 52), WHITE, anchor="lm", out=L(78) - 0.3)
    pop(s, t, L(78, 0.3), (140, 200), "無数の営みが積み重なって", F(SK, 60), WHITE, anchor="lm")
    pop(s, t, L(78, 2.2), (140, 300), "GDPの大部分になる", F(SK, 72), GOLD, anchor="lm")
@scene(L(80) - 0.3, CHT[85])
def s_house(s, t):
    heading(s, t, L(80, 0.2), "家族の暮らしにたとえると", y=140)
    d = ImageDraw.Draw(s); pa = prog(t, L(80, 0.6), 0.6); A = int(255 * pa)
    hx, hy = W / 2 + 160, 560
    d.polygon([(hx - 330, hy - 120), (hx, hy - 330), (hx + 330, hy - 120)], outline=LINE + (A,), width=5)
    d.rectangle([hx - 290, hy - 120, hx + 290, hy + 230], outline=LINE + (A,), width=5)
    pop(s, t, L(81, 0.3), (360, 420), "外で稼ぐ人", F(SK, 58), WHITE)
    arrow(s, t, L(81, 1.2), (500, 470), (hx - 300, 470))
    p = prog(t, L(81, 2.5), 0.6)
    if p > 0: d.ellipse([360 - 130, 420 - 130, 360 + 130, 420 + 130], outline=GOLD + (int(220 * p * (1 - prog(t, L(82, 0), 0.5))),), width=6)
    pop(s, t, L(81, 3.4), (360, 600), "スポットライトが当たる", F(GB, 34), GOLD, out=L(82))
    for j, (w, x) in enumerate([("食事をつくる", 1.4), ("家計のやりくり", 2.6), ("子ども・年寄りの世話", 3.6)]):
        pop(s, t, L(82, x), (hx, hy - 60 + j * 90), w, F(GB, 44), WHITE)
    pc = prog(t, L(82, 5.0), 1.0)
    if pc > 0:
        r = 190; ang = 360 * pc
        d.arc([hx - r - 40, hy - r + 20, hx + r + 40, hy + r + 20], -90, -90 + ang, fill=GOLD + (230,), width=6)
    pop(s, t, L(82, 6.0), (hx, hy + 290), "家の中の循環", F(SK, 52), GOLD)
    pop(s, t, L(84, 0.6), (W / 2, 960 - 40), "", F(GB, 10), WHITE)

# 第4章
@scene(L(85) - 0.2, L(90) - 0.3)
def s_q4(s, t):
    pop(s, t, L(87, 0.3), (W / 2, 380), "「景気は結局、輸出で決まる」？", F(SK, 80), PINK)
    pop(s, t, L(88, 1.4), (W / 2, 560), "→ かなりの真実がある", F(SK, 64), GOLD)
    pop(s, t, L(89, 1.5), (W / 2, 720), "例：リーマン・ショックで輸出が急減", F(SB, 50), WHITE)
@scene(L(90) - 0.3, L(92) - 0.3)
def s_swing(s, t):
    heading(s, t, L(90, 0.1), "輸出は、割合より「振れ幅」が大きい", y=150)
    d = ImageDraw.Draw(s); x0, x1, ym = 260, 1660, 380; u = prog(t, L(90, 0.6), 3.0)
    pts1 = [(x0 + (x1 - x0) * k / 200, ym + 12 * math.sin(k / 9)) for k in range(int(200 * u) + 1)]
    pts2 = [(x0 + (x1 - x0) * k / 200, ym + 230 + 95 * math.sin(k / 14) * (1 + 0.4 * math.sin(k / 41))) for k in range(int(200 * u) + 1)]
    if len(pts1) > 1:
        d.line(pts1, fill=WHITE + (255,), width=7); d.line(pts2, fill=GOLD + (255,), width=7)
    pop(s, t, L(90, 1.0), (x0, ym - 60), "国内の需要（大きいがゆっくり動く）", F(GB, 36), WHITE, anchor="lm")
    pop(s, t, L(90, 1.6), (x0, ym + 400), "輸出（小さいが大きく揺れる）", F(GB, 36), GOLD, anchor="lm")
    pop(s, t, L(90, 4.0), (W / 2, 880), "だから景気の「きっかけ」になりやすい", F(SK, 50), GOLD)
    note(s, "※考え方を示すイメージ図", prog(t, L(90), 0.5))
FLOW = ["輸出企業の利益", "賃金", "消費", "地域のお店", "そこで働く人の給料"]
@scene(L(92) - 0.3, L(95) - 0.3)
def s_flow(s, t):
    heading(s, t, L(92, 0.3), "きっかけが、暮らしまで届くか")
    xs = [230 + k * 365 for k in range(5)]
    for k, w in enumerate(FLOW):
        at_ = L(93, 0.3 + k * 1.3)
        popbox(s, t, at_, [xs[k] - 160, 450, xs[k] + 160, 580], ["輸出企業の\n利益", "賃金", "消費", "地域のお店", "そこで働く\n人の給料"][k], F(GB, 36), GOLD if k == 0 else WHITE)
        if k:
            thin = 1 - 0.75 * prog(t, L(94, 0.5), 1.0) if k >= 2 else 1
            arrow(s, t, at_ - 0.3, (xs[k - 1] + 165, 515), (xs[k] - 165, 515), w=max(2, int(10 * thin)))
    pop(s, t, L(94, 1.0), (W / 2, 720), "流れが細いと、好景気は暮らしまで届かない", F(SK, 52), PINK)
@scene(L(95) - 0.3, L(99) - 0.3)
def s_shift(s, t):
    pop(s, t, L(97, 0.6), (W / 2, 380), "「モノを売って稼ぐ国」", F(SK, 72), WHITE)
    arrow(s, t, L(97, 2.2), (W / 2, 450), (W / 2, 560), col=GOLD)
    pop(s, t, L(97, 2.6), (W / 2, 640), "「海外への投資で稼ぐ国」", F(SK, 80), GOLD)
BOP = [(2010, 9.5, 13.6), (2014, -10.5, 19.4), (2019, 0.4, 21.6), (2022, -15.7, 35.2), (2023, -6.5, 35.5)]
@scene(L(99) - 0.3, L(102) - 0.3)
def s_bop(s, t):
    heading(s, t, L(99, 0.2), "貿易収支と、海外からの利子・配当（兆円）", y=130, size=54)
    d = ImageDraw.Draw(s); y0 = 640; sc = 9.5
    d.line([(200, y0), (1720, y0)], fill=DIM + (200,), width=3)
    for j, (yr, tb, pi) in enumerate(BOP):
        cx = 360 + j * 300
        p1 = prog(t, L(99, 1.5 + j * 0.6), 0.8); p2 = prog(t, L(100, 1.5 + j * 0.5), 0.8)
        d.text((cx, y0 + 270), f"{yr}", font=F(GM, 32), fill=DIM + (255,), anchor="mm")
        if p1 > 0:
            h = tb * sc * p1; c = BLUE if tb >= 0 else RED
            d.rectangle([cx - 80, min(y0, y0 - h), cx - 10, max(y0, y0 - h)], fill=c + (255,))
            if p1 > 0.9: d.text((cx - 45, y0 - h + (-24 if tb >= 0 else 24)), f"{tb:+.0f}", font=F(GB, 28), fill=c + (255,), anchor="mm")
        if p2 > 0:
            h = pi * sc * p2; d.rectangle([cx + 10, y0 - h, cx + 80, y0], fill=GOLD + (255,))
            if p2 > 0.9: d.text((cx + 45, y0 - h - 24), f"{pi:.0f}", font=F(GB, 28), fill=GOLD + (255,), anchor="mm")
    pop(s, t, L(99, 1.0), (220, 200), "■ 貿易収支（赤字の年も）", F(GB, 34), BLUE, anchor="lm")
    pop(s, t, L(100, 1.0), (220, 250), "■ 第一次所得収支（海外からの利子・配当など）", F(GB, 34), GOLD, anchor="lm")
    note(s, "※財務省・日銀の国際収支統計をもとにした概数", prog(t, L(99), 0.5), xy=(W - 90, 1000 - 60))
@scene(L(102) - 0.3, CHT[107])
def s_abroad(s, t):
    xs = [W / 2 - 520, W / 2, W / 2 + 520]
    popbox(s, t, L(102, 1.0), [xs[0] - 200, 300, xs[0] + 200, 430], "海外で作り\n海外で売る", F(GB, 40), WHITE)
    popbox(s, t, L(103, 0.2), [xs[1] - 200, 300, xs[1] + 200, 430], "「輸出」の数字\nには出ない", F(GB, 40), DIM)
    popbox(s, t, L(103, 2.6), [xs[2] - 200, 300, xs[2] + 200, 430], "海外で\n再投資", F(GB, 40), GOLD)
    arrow(s, t, L(103, 0.0), (xs[0] + 205, 365), (xs[1] - 205, 365)); arrow(s, t, L(103, 2.4), (xs[1] + 205, 365), (xs[2] - 205, 365))
    popbox(s, t, L(103, 4.0), [W / 2 - 260, 600, W / 2 + 260, 720], "日本の賃金", F(GB, 44), PINK)
    d = ImageDraw.Draw(s); p = prog(t, L(103, 4.4), 0.8)
    if p > 0:
        for k in range(8):
            x = xs[2] - (xs[2] - (W / 2 + 270)) * k / 8; y = 440 + (600 - 440) * k / 8
            if k / 8 < p: d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=GOLD + (160,))
    pop(s, t, L(103, 5.0), (W / 2, 790), "なかなか回ってこない？", F(SB, 44), DIM)
    pop(s, t, L(106, 0.3), (W / 2, 900), "「海外で稼ぐ国」と「内側の循環」のあいだに、距離", F(SK, 50), GOLD)

# 第5章
@scene(L(107) - 0.3, L(111) - 0.3, P(4, "dark"))
def s_naiju(s, t):
    pop(s, t, L(108, 0.2), (W / 2, 300), "内需", F(SK, 110), GOLD)
    pop(s, t, L(108, 0.9), (W / 2, 440), "＝国内の人々が消費し、動くことで生まれる経済活動", F(SB, 48), WHITE)
    for j, w in enumerate(["家計の買い物", "設備投資", "住宅", "国・自治体の支出"]):
        popbox(s, t, L(109, 0.4 + j * 1.0), [W / 2 + (j - 1.5) * 400 - 170, 560, W / 2 + (j - 1.5) * 400 + 170, 660], w, F(GB, 38), WHITE)
@scene(L(111) - 0.3, L(115) - 0.3)
def s_small(s, t):
    pop(s, t, L(111, 0.2), (W / 2, 180), "最初に声を上げるのは、大企業ではない", F(SK, 58), WHITE, out=L(113) - 0.2)
    for j, w in enumerate(["個人商店", "町の工務店", "家族経営の食堂", "地方のタクシー会社"]):
        pop(s, t, L(112, 0.2 + j * 1.0), (W / 2 + (j - 1.5) * 430, 400), w, F(SK, 50), WHITE, out=L(113) - 0.2)
    pop(s, t, L(112, 4.6), (W / 2, 600), "静かに、体温が下がっていく", F(SK, 70), BLUE, out=L(113) - 0.2)
    for j, w in enumerate(["売上が減った", "客が来なくなった", "バイトを減らした", "自分の給料を削った"]):
        cx, cy = (560, 1360)[j % 2], (330, 620)[j // 2]
        popbox(s, t, L(113, 0.2 + j * 1.3), [cx - 300, cy - 80, cx + 300, cy + 80], "「" + w + "」", F(SK, 48), WHITE)
    pop(s, t, L(113, 6.0), (W / 2, 860), "数字になる前に、実感が先に来る", F(SB, 46), GOLD)
@scene(L(115) - 0.3, L(119) - 0.3, P(4, "bottom", zoom_in=False))
def s_24h(s, t):
    pop(s, t, L(115, 0.3), (140, 160), "24時間の灯りが、消えていく", F(SK, 64), WHITE, anchor="lm")
    for j, w in enumerate(["深夜のファミレス", "夜中の牛丼屋"]):
        pop(s, t, L(116, 0.2 + j * 1.6), (140, 280 + j * 80), w, F(SB, 48), DIM, anchor="lm")
    pop(s, t, L(118, 1.5), (140, 480), "コロナの前から、少しずつ", F(SK, 60), GOLD, anchor="lm")
@scene(L(119) - 0.3, L(121) - 0.3)
def s_tl24(s, t):
    d = ImageDraw.Draw(s); p = prog(t, L(119, 0.3), 1.0)
    d.line([(260, 540), (260 + 1400 * p, 540)], fill=LINE + (220,), width=5)
    for j, (x, y, w, c) in enumerate([(520, "2017年ごろ", "大手ファミレスが\n24時間営業を縮小", WHITE), (1400, "2020年", "コロナで深夜営業が\nさらに減る", DIM)]):
        at_ = L(119, 1.0 + j * 3.0)
        pq = prog(t, at_, 0.4)
        if pq > 0: d.ellipse([x - 16, 524, x + 16, 556], fill=GOLD + (int(255 * pq),))
        pop(s, t, at_, (x, 450), y, F(SK, 56), GOLD)
        p2 = prog(t, at_ + 0.3, 0.4)
        if p2 > 0: d.multiline_text((x, 680), w, font=F(GB, 42), fill=c + (int(255 * p2),), anchor="mm", align="center", spacing=12)
    pop(s, t, L(120, 0.4), (960, 300), "コロナより、3年も前", F(SK, 60), PINK)
    note(s, "※各社の発表による。時期は目安", prog(t, L(119), 0.5))
@scene(L(121) - 0.3, L(127) - 0.3)
def s_reasons(s, t):
    heading(s, t, L(121, 0.3), "24時間営業をやめた理由は、ひとつではない", y=170, size=56, out=L(124) - 0.2)
    for j, w in enumerate(["人手不足", "働き方の見直し", "夜の外食習慣の変化"]):
        popbox(s, t, L(122, 0.2 + j * 2.0), [W / 2 + (j - 1) * 540 - 230, 380, W / 2 + (j - 1) * 540 + 230, 520], w, F(GB, 46), WHITE, out=L(124) - 0.2)
    pop(s, t, L(124, 0.3), (W / 2, 360), "人手不足なのに", F(SK, 72), WHITE)
    pop(s, t, L(124, 1.6), (W / 2, 490), "賃金が十分に上がらなかった", F(SK, 80), GOLD)
    pop(s, t, L(124, 4.0), (W / 2, 640), "＝ 内側の循環が弱っていたしるし", F(SB, 52), BLUE)
    pop(s, t, L(126, 0.4), (W / 2, 800), "その「はず」が、起きにくかった", F(SB, 48), DIM)
@scene(L(127) - 0.3, L(131) - 0.3, P(5, "left"))
def s_shutter(s, t):
    pop(s, t, L(127, 0.3), (140, 260), "シャッターの閉まった店", F(SK, 64), WHITE, anchor="lm")
    pop(s, t, L(128, 0.5), (140, 400), "商店街の空き店舗率", F(SB, 48), DIM, anchor="lm")
    pop(s, t, L(128, 1.8), (140, 510), "1割超", F(SK, 110), GOLD, anchor="lm")
    pop(s, t, L(129, 1.5), (140, 680), "毎年、一軒ずつ", F(SK, 64), WHITE, anchor="lm")
    note(s, "※商店街実態調査などによる概数", prog(t, L(128), 0.5))
CYC = ["賃金が\n上がらない", "買い控え", "地域の店が\n閉まる", "空き\nテナント", "若者が\n都市へ", "残った人も\n買い控え"]
@scene(L(131) - 0.3, CHT[137])
def s_cycle(s, t):
    d = ImageDraw.Draw(s); cx, cy, R = W / 2, 540, 330
    starts = [L(132, 0.2), L(132, 2.4), L(132, 4.6), L(132, 6.4), L(133, 0.2), L(133, 2.2)]
    for k, w in enumerate(CYC):
        ang = math.radians(-90 + k * 60); x, y = cx + R * math.cos(ang), cy + R * math.sin(ang)
        p = prog(t, starts[k], 0.5)
        if p > 0:
            d.ellipse([x - 115, y - 78, x + 115, y + 78], fill=(22, 26, 34, int(240 * p)), outline=(BLUE if k else GOLD) + (int(255 * p),), width=4)
            d.multiline_text((x, y), w, font=F(GB, 34), fill=WHITE + (int(255 * p),), anchor="mm", align="center", spacing=6)
        if k:
            a0 = math.radians(-90 + (k - 1) * 60 + 22); a1 = math.radians(-90 + k * 60 - 22)
            pa = prog(t, starts[k] - 0.2, 0.4)
            if pa > 0: d.arc([cx - R, cy - R, cx + R, cy + R], math.degrees(a0), math.degrees(a0) + (math.degrees(a1) - math.degrees(a0)) * pa, fill=LINE + (220,), width=5)
    pz = prog(t, L(134, 0.2), 0.6)
    if pz > 0: d.arc([cx - R, cy - R, cx + R, cy + R], -90 + 5 * 60 + 22, -90 + 6 * 60 - 22, fill=GOLD + (int(255 * pz),), width=7)
    pop(s, t, L(135, 0.4), (cx, cy - 30), "悪循環", F(SK, 64), BLUE)
    pop(s, t, L(136, 0.2), (cx, cy + 50), "誰も悪くない", F(SB, 40), WHITE)

# 第6章
@scene(L(137) - 0.2, L(140) - 0.3)
def s_profit(s, t):
    for j in range(5):
        pop(s, t, L(138, 1.2 + j * 0.35), (W / 2 + (j - 2) * 90, 300 + j * 100), "過去最高益", F(SK, 70), (WHITE if j == 4 else DIM), dur=0.3)
    pop(s, t, L(139, 0.3), (W / 2, 880), "会社は、もうかっていた", F(SB, 52), GOLD)
@scene(L(140) - 0.3, L(146) - 0.3)
def s_yen(s, t):
    pop(s, t, L(140, 0.3), (W / 2, 160), "業績や株価は、暮らしと別の動きをすることがある", F(SB, 46), WHITE, out=L(143) - 0.3)
    pop(s, t, L(141, 1.6), (W / 2 - 380, 400), "100ドル", F(SK, 80), WHITE, out=L(143) - 0.3)
    pop(s, t, L(141, 2.6), (W / 2 + 280, 330), "1ドル100円なら 1万円", F(SK, 54), DIM, out=L(143) - 0.3)
    pop(s, t, L(141, 3.6), (W / 2 + 280, 470), "1ドル150円なら 1万5千円", F(SK, 60), GOLD, out=L(143) - 0.3)
    pop(s, t, L(142, 0.4), (W / 2, 680), "円安 → 輸出企業の利益を押し上げる", F(SK, 56), GOLD, out=L(143) - 0.3)
    # 天秤
    d = ImageDraw.Draw(s); pa = prog(t, L(143, 0.2), 0.6) ; tilt = 0.18 * prog(t, L(145, 0.6), 1.0)
    if pa > 0:
        A = int(255 * pa); cx, cy = W / 2, 330
        d.polygon([(cx, cy), (cx - 40, cy + 380), (cx + 40, cy + 380)], fill=LINE + (A,))
        lx, ly = cx - 520 * math.cos(tilt), cy - 520 * math.sin(tilt); rx, ry = cx + 520 * math.cos(tilt), cy + 520 * math.sin(tilt)
        d.line([(lx, ly), (rx, ry)], fill=LINE + (A,), width=8)
        box(s, [lx - 220, ly + 40, lx + 220, ly + 200], "企業\n円安で利益↑", F(GB, 40), GOLD, pa)
        box(s, [rx - 220, ry + 40, rx + 220, ry + 200], "家計\n輸入品が値上がり", F(GB, 40), PINK, pa)
    pop(s, t, L(143, 3.0), (W / 2 + 520, 680), "エネルギー・食料・日用品", F(GM, 36), DIM)
    pop(s, t, L(145, 1.0), (W / 2, 900), "同じ円安が、企業には追い風、家計には向かい風", F(SK, 52), WHITE)
@scene(L(146) - 0.3, L(151) - 0.3)
def s_wage(s, t):
    heading(s, t, L(146, 0.2), "企業の利益と、実質賃金", y=130)
    x0, x1, y0, y1 = 300, 1640, 240, 800; d = ImageDraw.Draw(s); pa = prog(t, L(146, 0.4), 0.4); A = int(255 * pa)
    d.line([(x0, y1), (x1, y1)], fill=DIM + (A,), width=3); d.line([(x0, y0), (x0, y1)], fill=DIM + (A,), width=3)
    for yr, xx in ((1997, 0), (2010, 0.5), (2023, 1)):
        d.text((x0 + (x1 - x0) * xx, y1 + 34), f"{yr}", font=F(GM, 30), fill=DIM + (A,), anchor="mm")
    u = prog(t, L(146, 2.0), 5.0)
    def prof(v): return 0.25 + 0.6 * v ** 1.6 - 0.12 * math.exp(-((v - 0.45) / 0.05) ** 2) + 0.02 * math.sin(v * 23)
    def wage(v): return 0.25 - 0.06 * v + 0.012 * math.sin(v * 17)
    for f, c in ((wage, PINK), (prof, GOLD)):
        pts = [(x0 + (x1 - x0) * k / 200, y1 - (y1 - y0) * f(k / 200)) for k in range(int(200 * u) + 1)]
        if len(pts) > 1: d.line(pts, fill=c + (255,), width=8, joint="curve")
    pop(s, t, L(146, 4.0), (x1 - 10, y1 - (y1 - y0) * 0.86 - 40), "企業の利益", F(GB, 38), GOLD, anchor="rm")
    pop(s, t, L(146, 4.0), (x1 - 10, y1 - (y1 - y0) * 0.19 + 40), "実質賃金", F(GB, 38), PINK, anchor="rm")
    popbox(s, t, L(148, 1.5), [x0 + 60, 290, x0 + 600, 420], "内部留保\n500兆円超", F(SK, 44), GOLD, fill=(40, 32, 22))
    pop(s, t, L(149, 0.5), (x0 + 330, 470), "現金の山ではなく、投資も含む", F(GM, 32), DIM)
    note(s, "※1997年を起点にした傾向のイメージ（法人企業統計・毎月勤労統計をもとにした概略）", pa, xy=(W - 90, 900))
@scene(L(151) - 0.3, CHT[155])
def s_gap(s, t):
    pop(s, t, L(151, 0.2), (W / 2, 280), "ニュースでは「過去最高益」", F(SB, 54), DIM)
    pop(s, t, L(151, 2.4), (W / 2, 380), "でも、暮らしは軽くならなかった", F(SB, 54), WHITE)
    pop(s, t, L(152, 0.0), (W / 2, 560), "数字と体感のズレ", F(SK, 120), GOLD, dur=0.7)
    pop(s, t, L(154, 0.5), (W / 2 - 360, 770), "外で稼ぐ力", F(SK, 60), WHITE)
    pop(s, t, L(154, 1.6), (W / 2 + 360, 770), "内側で回る力", F(SK, 60), PINK)

# 第7章
@scene(L(155) - 0.2, L(158) - 0.3)
def s_factors(s, t):
    for j, w in enumerate(["人口の減少", "高齢化", "非正規雇用の広がり", "将来への不安"]):
        popbox(s, t, L(156, 1.0 + j * 1.0), [W / 2 + (j - 1.5) * 420 - 180, 380, W / 2 + (j - 1.5) * 420 + 180, 480], w, F(GB, 38), DIM if t > L(157, 2) else WHITE)
    pop(s, t, L(157, 2.0), (W / 2, 640), "今日取り上げるのは：消費税", F(SK, 72), GOLD)
TAX = [(1989, 3), (1997, 5), (2014, 8), (2019, 10)]
@scene(L(158) - 0.3, L(160) - 0.3)
def s_tax(s, t):
    heading(s, t, L(158, 0.1), "消費税率の推移", y=140)
    d = ImageDraw.Draw(s); base = 820
    for j, (yr, r) in enumerate(TAX):
        at_ = L(158, 0.4 + j * 1.9); p = prog(t, at_, 0.6); x = 380 + j * 380; h = r * 52 * p
        if p > 0:
            d.rectangle([x - 110, base - h, x + 110, base], fill=(GOLD if j == 3 else WHITE) + (int(255 * min(1, p * 2)),))
            d.text((x, base - h - 40), f"{r}%", font=F(SK, 56), fill=GOLD + (255,), anchor="mm")
            d.text((x, base + 44), f"{yr}年", font=F(GB, 38), fill=DIM + (255,), anchor="mm")
    pop(s, t, L(158, 7.0), (1520, 930), "（食品などは8%）", F(GM, 32), DIM)
@scene(L(160) - 0.3, L(164) - 0.3)
def s_drop(s, t):
    heading(s, t, L(160, 0.2), "引き上げ直後のGDP（前の期比・年率）", y=150, size=54)
    d = ImageDraw.Draw(s); y0 = 360
    for j, (lab, v, at_) in enumerate([("2014年 4〜6月期", 7, L(160, 2.0)), ("2019年 10〜12月期", 7, L(161, 0.5))]):
        x = W / 2 + (j * 2 - 1) * 360; p = prog(t, at_, 0.8); h = v * 55 * p
        d.line([(x - 220, y0), (x + 220, y0)], fill=DIM + (200,), width=3)
        if p > 0:
            d.rectangle([x - 120, y0, x + 120, y0 + h], fill=(BLUE if j == 0 else RED) + (255,))
            d.text((x, y0 + h + 50), f"約−{v}%", font=F(SK, 60), fill=WHITE + (255,), anchor="mm")
            d.text((x, y0 - 50), lab, font=F(GB, 40), fill=WHITE + (255,), anchor="mm")
    pop(s, t, L(162, 0.0), (W / 2, 940 - 40), "コロナが本格的に広がる、直前", F(SK, 52), PINK)
    note(s, "※内閣府の四半期GDP速報（改定値）をもとにした概数", prog(t, L(160), 0.5), xy=(W - 90, 960))
@scene(L(164) - 0.3, L(171) - 0.3)
def s_save(s, t):
    pop(s, t, L(164, 0.3), (W / 2, 300), "駆け込み需要 → 反動減", F(SB, 52), DIM, out=L(165) - 0.2)
    pop(s, t, L(165, 0.3), (W / 2, 470), "「一時的な落ち込み」は", F(SK, 64), WHITE, out=L(167) - 0.2)
    pop(s, t, L(165, 1.8), (W / 2, 590), "本当に一時的だったのか", F(SK, 76), GOLD, out=L(167) - 0.2)
    for j, w in enumerate(["外食を減らす", "旅行を控える", "まとめ買いを先送り"]):
        popbox(s, t, L(168, 0.2 + j * 1.3), [W / 2 + (j - 1) * 520 - 220, 300, W / 2 + (j - 1) * 520 + 220, 420], w, F(GB, 42), WHITE)
    pop(s, t, L(168, 5.0), (W / 2, 520), "一つひとつは、合理的な選択", F(SB, 46), DIM)
    pop(s, t, L(169, 1.4), (W / 2, 680), "地域の店や観光地の体力が、少しずつ削られる", F(SK, 54), PINK)
@scene(L(171) - 0.3, L(173) - 0.3)
def s_fallacy(s, t):
    pop(s, t, L(171, 0.3), (W / 2, 220), "合成の誤謬（ごびゅう）", F(SK, 80), GOLD)
    popbox(s, t, L(171, 2.6), [260, 380, 900, 600], "一人が節約\n→ 正しい", F(SK, 52), WHITE)
    popbox(s, t, L(171, 4.6), [1020, 380, 1660, 600], "全員が節約\n→ 店が苦しくなる", F(SK, 52), PINK)
    arrow(s, t, L(171, 4.2), (905, 490), (1015, 490))
@scene(L(173) - 0.3, CHT[177])
def s_neutral(s, t):
    pop(s, t, L(172, 0.0) if False else L(173, 0.2), (W / 2, 300), "消費税の是非は、この動画では問わない", F(SK, 58), WHITE, out=L(175) - 0.2)
    pop(s, t, L(173, 0.8), (W / 2, 450), "社会保障を支える大事な財源", F(SB, 50), DIM, out=L(175) - 0.2)
    pop(s, t, L(173, 3.4), (W / 2, 560), "賛成にも反対にも、それぞれの理由", F(SB, 50), DIM, out=L(175) - 0.2)
    pop(s, t, L(175, 0.5), (W / 2, 400), "2019年末、内需の足腰は", F(SK, 66), WHITE)
    pop(s, t, L(175, 2.5), (W / 2, 520), "どれほど強かったか", F(SK, 80), GOLD)
    pop(s, t, L(176, 0.4), (W / 2, 720), "コロナの前から、何かが弱っていた可能性", F(SB, 50), BLUE)

# 第8章
@scene(L(177) - 0.3, L(185) - 0.3, P(6, "dark", zoom_in=False))
def s_covid(s, t):
    pop(s, t, L(177, 0.2), (W / 2, 260), "2020年", F(SK, 90), WHITE, out=L(180) - 0.3)
    for j, w in enumerate(["飲食店が閉まった", "観光が止まった", "イベントが消えた", "人が動かなくなった"]):
        pop(s, t, L(178, 0.2 + j * 1.7), (W / 2, 400 + j * 90), w, F(SB, 50), WHITE, out=L(180) - 0.3)
    pop(s, t, L(180, 0.2), (W / 2, 360), "実質GDP", F(SB, 54), DIM, out=L(183) - 0.3)
    pop(s, t, L(180, 1.6), (W / 2, 490), "前年比 4%台のマイナス", F(SK, 80), PINK, out=L(183) - 0.3)
    pop(s, t, L(184, 0.3), (W / 2, 360), "「壊した」のではなく", F(SK, 70), WHITE)
    pop(s, t, L(184, 2.0), (W / 2, 500), "弱っていた地盤に、大雨を降らせた", F(SK, 76), GOLD)
    note(s, "※内閣府の国民経済計算をもとにした概数", prog(t, L(180), 0.5) * (1 - prog(t, L(183) - 0.3, 0.4)))
@scene(L(185) - 0.3, CHT[191])
def s_ground(s, t):
    d = ImageDraw.Draw(s)
    for j, (lab, weak) in enumerate([("固い地盤", False), ("弱った地盤", True)]):
        cx = W / 2 + (j * 2 - 1) * 440; gy = 560; pa = prog(t, L(185, 0.3 + j * 0.6), 0.5); A = int(255 * pa)
        if pa <= 0: continue
        col = (110, 90, 70) if not weak else (80, 70, 60)
        crack = prog(t, L(186, 0.5), 2.0) if weak else 0
        d.rectangle([cx - 320, gy, cx + 320, gy + 260], fill=col + (A,))
        for k in range(5):
            x = cx - 260 + k * 130; yy = gy - 80 + 8 * math.sin(t * 2 + k)
            d.rectangle([x - 40, yy, x + 40, gy - 2 + (crack * 60 * (1 if k % 2 else 0.4))], fill=(200, 190, 170, A))
        if weak and crack > 0:
            d.line([(cx - 200, gy), (cx - 120, gy + 120 * crack), (cx - 40, gy + 60 * crack), (cx + 60, gy + 200 * crack)], fill=(20, 20, 20, A), width=6)
        for k in range(30):
            rx = cx - 320 + (k * 37 % 640); ry = 180 + ((t * 600 + k * 53) % 300)
            d.line([(rx, ry), (rx - 6, ry + 26)], fill=(150, 180, 220, int(160 * pa)), width=3)
        d.text((cx, gy + 320), lab, font=F(SK, 52), fill=(WHITE if not weak else PINK) + (A,), anchor="mm")
    pop(s, t, L(188, 0.5), (W / 2, 140), "揺れの深さ・回復の速さに、地盤の状態が関わる", F(SB, 46), WHITE, out=L(190, 1.6))
    pop(s, t, L(190, 2.0), (W / 2, 140), "コロナは「地盤」を目に見えるようにした", F(SK, 54), GOLD)

# 第9章
@scene(L(191) - 0.2, L(194) - 0.3)
def s_q9(s, t):
    pop(s, t, L(191, 0.8), (W / 2, 420), "ニュースの、どこを見ればいい？", F(SK, 80), PINK)
    pop(s, t, L(192, 2.0), (W / 2, 600), "見る場所を、少し増やすヒント", F(SB, 52), GOLD)
@scene(L(194) - 0.3, L(197) - 0.3)
def s_real(s, t):
    heading(s, t, L(194, 0.2), "① 名目と実質を分ける", col=GOLD, y=180)
    pop(s, t, L(195, 0.3), (W / 2 - 400, 420), "給料 ＋3%", F(SK, 76), WHITE)
    pop(s, t, L(195, 1.8), (W / 2 + 400, 420), "物価 ＋4%", F(SK, 76), PINK)
    arrow(s, t, L(195, 3.2), (W / 2, 500), (W / 2, 600), col=GOLD)
    pop(s, t, L(195, 3.6), (W / 2, 690), "実質は −1%", F(SK, 96), GOLD)
    pop(s, t, L(195, 5.0), (W / 2, 830), "買えるものは、むしろ減っている", F(SB, 48), DIM)
@scene(L(197) - 0.3, L(200) - 0.3)
def s_where(s, t):
    heading(s, t, L(197, 0.2), "② それは、どこで稼いだお金か", col=GOLD, y=180)
    for j, w in enumerate(["海外で稼いだ？", "国内で稼いだ？", "円安で増えた？"]):
        popbox(s, t, L(198, 0.2 + j * 1.6), [W / 2 + (j - 1) * 540 - 230, 420, W / 2 + (j - 1) * 540 + 230, 560], w, F(SK, 50), WHITE)
    pop(s, t, L(198, 5.5), (W / 2, 720), "暮らしへの届き方が変わる", F(SB, 52), PINK)
@scene(L(200) - 0.3, L(204) - 0.3)
def s_view(s, t):
    heading(s, t, L(200, 0.2), "③ 自分の目に入る景色", col=GOLD, y=180, out=L(203) - 0.3)
    for j, w in enumerate(["よく行く店の営業時間", "商店街の空き店舗", "駅前の人通り"]):
        pop(s, t, L(201, 0.4 + j * 2.4), (W / 2, 380 + j * 120), w, F(SK, 60), WHITE, out=L(203) - 0.3)
    pop(s, t, L(202, 1.5), (W / 2, 800), "統計に表れるより、ずっと先に", F(SB, 48), GOLD, out=L(203) - 0.3)
    for j, w in enumerate(["① 名目と実質を分ける", "② どこで稼いだお金か", "③ 自分の目に入る景色"]):
        popbox(s, t, L(203, 0.0 + j * 0.4), [W / 2 - 520, 300 + j * 170, W / 2 + 520, 430 + j * 170], w, F(SK, 58), GOLD if j == 2 else WHITE)
@scene(L(204) - 0.3, L(207) - 0.3, P(1, "dark"))
def s_coffee(s, t):
    pop(s, t, L(204, 2.6), (W / 2, 420), "経済の大部分は、朝のコーヒーや", F(SK, 62), WHITE)
    pop(s, t, L(204, 4.2), (W / 2, 530), "週末の美容院の中にある", F(SK, 62), WHITE)
    pop(s, t, L(205, 0.8), (W / 2, 690), "暮らしの景色を見ること ＝ 経済の観察", F(SK, 58), GOLD)
@scene(L(207) - 0.3, CHT[214])
def s_spot(s, t):
    d = ImageDraw.Draw(s); both = prog(t, L(210, 2.0), 1.2)
    pop(s, t, L(209, 0.3), (W / 2, 170), "輸出企業は、今も大切な稼ぎ手", F(SB, 50), WHITE, out=L(210) - 0.2)
    for j, (w, c) in enumerate([("外で稼ぐ力", WHITE), ("内側で回る力", PINK)]):
        cx = W / 2 + (j * 2 - 1) * 400; pa = prog(t, L(210, 0.3), 0.6)
        bright = 1.0 if j == 0 else 0.25 + 0.75 * both
        if pa > 0:
            cone = Image.new("RGBA", (W, H)); cd = ImageDraw.Draw(cone)
            cd.polygon([(cx - 40, 140), (cx + 40, 140), (cx + 260, 760), (cx - 260, 760)], fill=(255, 240, 200, int(70 * pa * bright)))
            cone = cone.filter(ImageFilter.GaussianBlur(14)); s.alpha_composite(cone)
            d.ellipse([cx - 260, 720, cx + 260, 800], fill=(255, 240, 200, int(60 * pa * bright)))
            txt(s, (cx, 640), w, F(SK, 66), c, a=pa * (0.35 + 0.65 * bright))
    pop(s, t, L(210, 4.0), (W / 2, 900), "両方を、同じ明るさで照らせていたか", F(SK, 54), GOLD)
    pop(s, t, L(212, 1.6), (W / 2, 250), "光の当たり方は、言葉で決まることがある", F(SB, 46), WHITE)

# おわりに
@scene(L(214) - 0.3, L(221) - 0.3, P(7, "left"))
def s_end1(s, t):
    pop(s, t, L(215, 0.3), (140, 250), "日本は、輸出大国だった", F(SK, 64), WHITE, anchor="lm", out=L(216) - 0.2)
    pop(s, t, L(215, 1.8), (140, 350), "── それは、たぶん正しい", F(SB, 48), DIM, anchor="lm", out=L(216) - 0.2)
    pop(s, t, L(216, 0.4), (140, 250), "でも、日々を支えていたのは", F(SK, 60), WHITE, anchor="lm")
    for j, w in enumerate(["町で働き", "地域で買い物をし", "近所の店に顔を出す"]):
        pop(s, t, L(217, 0.2 + j * 1.6), (140, 380 + j * 80), w, F(SB, 48), WHITE, anchor="lm")
    pop(s, t, L(218, 0.6), (140, 660), "「内側の循環」", F(SK, 76), GOLD, anchor="lm")
    pop(s, t, L(220, 2.0), (140, 780), "「輸出大国」という言葉は、変化を覆い隠す幕にも", F(SB, 44), DIM, anchor="lm")
@scene(L(221) - 0.3, L(224) - 0.3)
def s_end2(s, t):
    pop(s, t, L(221, 0.0), (W / 2, 330), "企業は元気なのに、暮らしは楽にならない。", F(SK, 62), WHITE, dur=0.7)
    pop(s, t, L(221, 4.0), (W / 2, 460), "数字は改善しているのに、体感が追いつかない。", F(SK, 62), WHITE, dur=0.7)
    pop(s, t, L(222, 0.4), (W / 2, 640), "うまく言葉にできなかった、そのズレ", F(SB, 50), DIM, dur=0.7)
    pop(s, t, L(223, 2.6), (W / 2, 780), "「失われた記憶の破片」", F(SK, 70), GOLD, dur=0.7)
@scene(L(224) - 0.3, L(228) - 0.4, P(7, "dark", zoom_in=False))
def s_end3(s, t):
    pop(s, t, L(226, 1.0), (W / 2, 420), "内側で生きていた経済の循環が", F(SK, 62), WHITE)
    pop(s, t, L(226, 3.0), (W / 2, 540), "見えにくくなっていたとしたら", F(SK, 62), WHITE)
    pop(s, t, L(227, 0.4), (W / 2, 700), "静かで、根の深い話", F(SK, 66), GOLD)
@scene(L(228) - 0.4, L(232) - 0.4)
def s_final(s, t):
    pop(s, t, L(228, 0.1), (W / 2, 260), "私たちは「何を輸出しているか」はよく覚えていて", F(SK, 56), WHITE, dur=0.8, out=L(230) - 0.4)
    pop(s, t, L(229, 0.2), (W / 2, 400), "「何によって暮らしが支えられていたか」を", F(SK, 60), GOLD, dur=0.8, out=L(230) - 0.4)
    pop(s, t, L(229, 2.6), (W / 2, 530), "少し忘れ始めていたのかもしれない", F(SK, 56), WHITE, dur=0.8, out=L(230) - 0.4)
    f = F(SK, 86)
    pop(s, t, L(230, 0.1), (W / 2, 380), "失われたのは、経済そのものではない", f, WHITE, dur=0.8)
    pop(s, t, L(231, 0.3), (W / 2, 560), "その経済を、どう感じていたかという", F(SK, 64), WHITE, dur=0.8)
    pop(s, t, L(231, 2.4), (W / 2, 700), "「記憶」", F(SK, 120), GOLD, dur=1.0)
@scene(L(232) - 0.4, TOTAL, P(1, "dark", zoom_in=False))
def s_endcard(s, t):
    pop(s, t, L(233, 0.6), (W / 2, 460), "「そういえば、自分もそう思い込んでいたかもしれない」", F(SK, 56), WHITE, dur=0.8, out=E(233) + 0.3)
    a = E(234) + 0.5
    pop(s, t, a, (W / 2, 380), "日本は本当に「輸出大国」だったのか", F(SK, 70), WHITE, dur=0.8)
    pop(s, t, a + 0.6, (W / 2, 500), "ご視聴ありがとうございました", F(SB, 50), GOLD, dur=0.8)
    pop(s, t, a + 1.2, (W / 2, 700), "※数値は概数で、時期や統計により異なります。本動画は考察であり、断定するものではありません。", F(GM, 30), DIM, dur=0.8)
    pop(s, t, a + 1.4, (W / 2, 750), "※画像の一部とナレーション音声はAIで生成しています。", F(GM, 30), DIM, dur=0.8)

# ---------- 字幕・話者・章表示 ----------
def wrap(s, n=30):
    if len(s) <= n: return [s]
    k = math.ceil(len(s) / n); out = []; rest = s
    while len(rest) > n and len(out) < k - 1:
        h = len(rest) / (k - len(out))
        cands = [i for i, c in enumerate(rest[:n]) if c in "、。」？"]
        cut = min(cands, key=lambda i: abs(i + 1 - h)) if cands else int(h) - 1
        if abs(cut + 1 - h) > 9: cut = min(n, int(h)) - 1
        out.append(rest[:cut + 1]); rest = rest[cut + 1:]
    out.append(rest); return out
def chap_of(t):
    cur = "オープニング"
    for i, (no, nm) in sorted(CHAP_START.items()):
        if t >= CHT[i]: cur = f"{no}　{nm.replace(chr(10), ' ')}"
    return cur
def captions(s, t):
    d = ImageDraw.Draw(s)
    for i in range(1, N + 1):
        a = min(prog(t, L(i) - 0.08, 0.15), 1 - prog(t, E(i) + 0.12, 0.15))
        if a <= 0: continue
        name, col = SPK[LN[i - 1]["sp"]]
        rows = wrap(LN[i - 1]["text"]); lh = 62; y0 = 1000 - lh * (len(rows) - 1)
        bw = max(tw(r, F(GB, 46)) for r in rows) + 80
        d.rounded_rectangle([W / 2 - bw / 2, y0 - 46, W / 2 + bw / 2, 1000 + 40], radius=14, fill=(0, 0, 0, int(140 * a)))
        nx = W / 2 - bw / 2
        d.rounded_rectangle([nx, y0 - 96, nx + tw(name, F(GB, 34)) + 40, y0 - 50], radius=10, fill=col + (int(235 * a),))
        d.text((nx + 20, y0 - 73), name, font=F(GB, 34), fill=(20, 20, 24, int(255 * a)), anchor="lm")
        for k, r in enumerate(rows):
            d.text((W / 2, y0 + k * lh), r, font=F(GB, 46), fill=WHITE + (int(255 * a),), anchor="mm",
                   stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
    if TITLE_T + 6 < t:
        txt(s, (60, 54), chap_of(t), F(GM, 28), DIM, a=0.9, anchor="lm", shadow=True)

K = 0.84
def shrink(s):
    out = lay(); sm = s.resize((int(W * K), int(H * K)), Image.BILINEAR)
    out.alpha_composite(sm, (int(W * (1 - K) / 2), 28)); return out
NOSCALE = set()
def frame(t):
    base = None
    for a, b, bg, fn in SC:
        if bg and a - 0.6 <= t <= b + 0.6:
            al = win(t, a - 0.3, b + 0.3, 0.6, 0.6)
            if al > 0:
                ph = photo(bg[1], t, a, b, bg[3], bg[4], bg[2])
                base = ph if base is None and al >= 1 else Image.blend(base or code_bg(t), ph, al)
    im = base if base is not None else code_bg(t)
    for a, b, bg, fn in SC:
        if a - 0.5 <= t <= b + 0.5:
            al = win(t, a - 0.25, b + 0.25, 0.4, 0.4)
            if al <= 0: continue
            s = lay(); fn(s, t)
            if fn.__name__ not in ("s_title", "_c", "s_endcard"): s = shrink(s)
            im.alpha_composite(mul_alpha(s, al))
    top = lay(); captions(top, t); im.alpha_composite(top)
    f = min(prog(t, 0, 0.8), 1 - prog(t, TOTAL - 1.2, 1.2))
    if f < 1: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, f)
    return im.convert("RGB")

SE_LIST = [("jingle", 0.3, 0.55), ("title", TITLE_T + 0.1, 0.8)] + [("chapter", CHT[i] + 0.1, 0.6) for i in CHAP_START] + [
    ("pop", L(53, 1.6), 0.5), ("bar", L(55, 4.4), 0.5), ("bar", L(60, 0.3), 0.5), ("bar", L(65, 1.0), 0.5), ("pop", L(68, 0.5), 0.5),
    ("crowd", L(36) - 0.5, 0.35), ("tick", L(30, 4.0), 0.5), ("tick", L(30, 5.3), 0.5), ("tick", L(30, 6.6), 0.5), ("tick", L(30, 7.9), 0.5),
    ("bar", L(99, 1.5), 0.5), ("bar", L(100, 1.5), 0.5), ("shutter", L(129, 1.0), 0.45), ("news", L(138, 1.1), 0.5),
    ("bar", L(146, 2.0), 0.45), ("tick", L(158, 0.4), 0.5), ("tick", L(158, 2.3), 0.5), ("tick", L(158, 4.2), 0.5), ("tick", L(158, 6.1), 0.5),
    ("pop", L(160, 2.0), 0.5), ("pop", L(161, 0.5), 0.5), ("rain", L(177) - 0.5, 0.35), ("rain", L(185) - 0.5, 0.3),
    ("pop", L(195, 3.6), 0.5), ("pop", L(203, 0.0), 0.5), ("afterglow", L(228) - 0.6, 0.6), ("ending", E(234) + 0.4, 0.6)]

if __name__ == "__main__":
    json.dump({"T": T, "DUR": DUR, "TOTAL": TOTAL, "TITLE_T": TITLE_T, "CHT": CHT,
               "SE": SE_LIST, "SP": [x["sp"] for x in LN]}, open("timing.json", "w"), ensure_ascii=False)
    if sys.argv[1:2] == ["timing"]: print("TOTAL", TOTAL); sys.exit()
    if sys.argv[1:2] == ["--preview"]:
        for v in sys.argv[2].split(","): frame(float(v)).save(f"prev/p_{float(v):07.1f}.png")
        sys.exit()
    if sys.argv[1:2] == ["--part"]:
        k, n = map(int, sys.argv[2].split("/")); NFR = int(TOTAL * FPS)
        i0, i1 = NFR * k // n, NFR * (k + 1) // n; os.makedirs("parts", exist_ok=True)
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", f"parts/part_{k}.mp4"], stdin=subprocess.PIPE)
        for i in range(i0, i1):
            p.stdin.write(frame(i / FPS).tobytes())
            if (i - i0) % 600 == 0: print(f"part{k} {i - i0}/{i1 - i0}", flush=True)
        p.stdin.close(); p.wait(); print(f"part{k} ALLDONE", flush=True)
