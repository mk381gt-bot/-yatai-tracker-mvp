"""輸出大国回のショート（縦1080x1920, 30fps）。
使い方: python3 render_short.py s1 [--preview 3,10,...]   → s1_video.mp4 / prev_s1_*.png
"""
import math, subprocess, sys, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
NF = "/usr/share/fonts/opentype/noto/"
SB, SK, GB, GM = NF + "NotoSerifCJK-Bold.ttc", NF + "NotoSerifCJK-Black.ttc", NF + "NotoSansCJK-Bold.ttc", NF + "NotoSansCJK-Medium.ttc"
_fc = {}
def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s, index=0)
    return _fc[(p, s)]
WHITE = (240, 236, 226); GOLD = (232, 192, 116); DIM = (130, 136, 140); RED = (205, 80, 64)
BLUE = (120, 165, 210); PINK = (236, 160, 170); LINE = (170, 155, 125)
SPK = {"M": ("ミーピー", GOLD), "Y": ("ユイ", PINK)}
S = sys.argv[1]
LN = [l.split("|") for l in open(f"{S}.txt").read().strip().split("\n")]; N = len(LN)
DUR = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
       f"vo_{S}/{i:02d}.mp3"]).decode()) for i in range(1, N + 1)]
T = []; t = 0.7
for i in range(N):
    if i: t += 0.3 if LN[i][0] != LN[i - 1][0] else 0.45
    if i == N - 1: t += 0.4
    T.append(t); t += DUR[i]
TOTAL = t + 2.2
def L(i, x=0.0): return T[i - 1] + x
def E(i): return T[i - 1] + DUR[i - 1]
def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def prog(t, a, d=0.5): return ease((t - a) / d)
def win(t, a, b, fi=0.35, fo=0.35): return min(prog(t, a, fi), 1 - prog(t, b - fo, fo))

def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    base = np.array([14, 20, 30]) * (1 - y[..., None]) + np.array([28, 22, 18]) * y[..., None]
    r = np.sqrt((x * 0.9) ** 2 + ((y - 0.42) * 1.6) ** 2)
    glow = np.clip(1 - r, 0, 1)[..., None] ** 2 * np.array([36, 28, 20])
    return np.clip((base + glow) * np.clip(1.15 - 0.5 * r, 0, 1)[..., None], 0, 255)
_bg = make_bg(); rng = np.random.default_rng(5)
BGS = [Image.fromarray(np.clip(_bg + rng.normal(0, 4.0, (H, W, 1)), 0, 255).astype(np.uint8)).convert("RGBA") for _ in range(4)]
IM = {}
def photo(k, t, a, b):
    if k not in IM:
        im = Image.open(f"../img/{k}.png").convert("RGB"); s = H * 1.1 / im.height
        IM[k] = im.resize((int(im.width * s), int(H * 1.1)), Image.LANCZOS)
    im = IM[k]; u = max(0, min(1, (t - a) / max(1, b - a))); z = 1 + 0.06 * u
    cw, ch = W * 1.1 / z, H * 1.1 / z
    cx = im.width / 2 + (u - 0.5) * 160; cy = im.height / 2
    fr = im.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)).convert("RGBA")
    sh = Image.new("RGBA", (W, H), (6, 8, 12, 150)); fr.alpha_composite(sh); return fr

def lay(): return Image.new("RGBA", (W, H))
def mul(im, a):
    if a < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im
def tw(s, f): return ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(s, font=f)
def txt(s, xy, text, font, col, a=1.0, rise=1.0, anchor="mm"):
    if a <= 0: return
    d = ImageDraw.Draw(s); x, y = xy[0], xy[1] + 26 * (1 - rise); A = int(255 * a)
    d.text((x + 3, y + 4), text, font=font, fill=(0, 0, 0, int(A * 0.7)), anchor=anchor)
    d.text((x, y), text, font=font, fill=col + (A,), anchor=anchor)
def pop(s, t, a, xy, text, font, col, out=None, dur=0.4, anchor="mm"):
    p = prog(t, a, dur); o = 1 - prog(t, out, 0.3) if out is not None else 1
    txt(s, xy, text, font, col, a=p * o, rise=p, anchor=anchor)
def box(s, t, a, rect, label, font, col, fill=(20, 24, 30)):
    p = prog(t, a, 0.4)
    if p <= 0: return
    d = ImageDraw.Draw(s); A = int(255 * p); dy = 20 * (1 - p)
    d.rounded_rectangle([rect[0], rect[1] + dy, rect[2], rect[3] + dy], radius=20, outline=col + (A,), width=4, fill=fill + (int(225 * p),))
    d.multiline_text(((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2 + dy), label, font=font, fill=col + (A,), anchor="mm", align="center", spacing=10)
def hbar(s, x, y, wmax, h, frac, col, label, val, a=1.0):
    d = ImageDraw.Draw(s); A = int(255 * a)
    d.rounded_rectangle([x, y, x + wmax, y + h], radius=h // 2, fill=(255, 255, 255, int(16 * a)))
    if frac > 0.01: d.rounded_rectangle([x, y, x + max(h, wmax * frac), y + h], radius=h // 2, fill=col + (A,))
    d.text((x - 24, y + h / 2), label, font=F(GB, 40), fill=col + (A,), anchor="rm")
    if val and frac > 0.05: d.text((x + wmax * frac + 20, y + h / 2), val, font=F(GB, 38), fill=col + (A,), anchor="lm")
def note(s, text, a=1.0): txt(s, (W / 2, 1230), text, F(GM, 28), DIM, a=a)

SC = []
def scene(a, b, ph=None):
    def deco(fn): SC.append((a, b, ph, fn)); return fn
    return deco
CX = W / 2

if S == "s1":
    TOPIC = "日本は本当に「輸出大国」だったのか"
    @scene(0, L(2) - 0.2, 2)
    def a1(s, t):
        pop(s, t, 0.2, (CX, 640), "日本は", F(SK, 110), WHITE)
        pop(s, t, 0.5, (CX, 800), "「輸出大国」？", F(SK, 130), GOLD)
    @scene(L(2) - 0.2, L(4) - 0.2)
    def a2(s, t):
        pop(s, t, L(2, 1.4), (CX, 560), "輸出は、GDPの", F(SK, 84), WHITE)
        pop(s, t, L(2, 2.4), (CX, 720), "何割？", F(SK, 150), GOLD)
        pop(s, t, L(3, 0.6), (CX, 960), "半分くらい？", F(SK, 90), PINK)
    @scene(L(4) - 0.2, L(6) - 0.2)
    def a3(s, t):
        d = ImageDraw.Draw(s); p = prog(t, L(4, 0.6), 1.2); r = 300; cx, cy = CX, 700
        if p > 0:
            d.pieslice([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * p, fill=(70, 74, 80, 255))
            d.pieslice([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * min(p, 0.2), fill=GOLD + (255,))
        pop(s, t, L(4, 1.6), (CX, 1110), "輸出 約2割", F(SK, 110), GOLD)
        pop(s, t, L(5, 0.0), (cx + 150, cy - 170), "えっ！", F(SK, 70), PINK)
        note(s, "※近年の概数。時期により変動", prog(t, L(4, 1.6), 0.4))
    CTY = [("ドイツ", 0.47, "約4〜5割"), ("韓国", 0.44, "約4割"), ("日本", 0.21, "約2割"), ("アメリカ", 0.12, "約1割")]
    @scene(L(6) - 0.2, L(7) - 0.2)
    def a4(s, t):
        pop(s, t, L(6, 0.1), (CX, 420), "輸出の対GDP比", F(SK, 72), WHITE)
        for j, (n, v, lab) in enumerate(CTY):
            p = prog(t, L(6, 0.2 + j * 0.9 if j < 2 else 4.0 + (j - 2) * 0.8), 0.8)
            if p > 0: hbar(s, 280, 560 + j * 150, 560, 80, v * 1.6 * p, GOLD if n == "日本" else WHITE, n, lab if p > 0.8 else "", min(1, p * 3))
        pop(s, t, L(6, 5.6), (CX, 1180), "輸出に頼る割合が小さい国", F(SK, 64), GOLD)
        note(s, "※年により変動する概数", prog(t, L(6), 0.4) * 0 + 0)
    @scene(L(7) - 0.2, L(9) - 0.2, 1)
    def a5(s, t):
        pop(s, t, L(7, 0.2), (CX, 420), "残りの8割は？", F(SK, 96), WHITE)
        for j, (w, x) in enumerate([("朝の喫茶店のコーヒー", 0.2), ("町のクリニック", 2.1), ("介護士さんの夜勤", 3.6)]):
            box(s, t, L(8, x), [120, 620 + j * 170, W - 120, 750 + j * 170], w, F(SK, 56), WHITE)
        pop(s, t, L(8, 5.4), (CX, 1180), "私たちの毎日の暮らし", F(SK, 80), GOLD)
    @scene(L(9) - 0.2, L(10) - 0.1)
    def a6(s, t):
        pop(s, t, L(9, 0.3), (CX, 560), "「何を輸出しているか」は", F(SK, 64), WHITE, dur=0.6)
        pop(s, t, L(9, 1.4), (CX, 660), "よく覚えていて", F(SK, 64), WHITE, dur=0.6)
        pop(s, t, L(9, 3.4), (CX, 830), "「何に暮らしを", F(SK, 80), GOLD, dur=0.6)
        pop(s, t, L(9, 4.0), (CX, 950), "支えられていたか」を", F(SK, 80), GOLD, dur=0.6)
        pop(s, t, L(9, 5.8), (CX, 1110), "忘れ始めていたのかもしれない", F(SB, 58), WHITE, dur=0.6)
else:
    TOPIC = "日本は本当に「輸出大国」だったのか"
    @scene(0, L(2) - 0.2, 4)
    def b1(s, t):
        for j in range(4):
            pop(s, t, 0.2 + j * 0.25, (CX + (j - 1.5) * 40, 420 + j * 110), "過去最高益", F(SK, 96), WHITE if j == 3 else DIM, dur=0.3)
        pop(s, t, L(1, 2.6), (CX, 960), "なのに、なぜ", F(SK, 100), PINK)
        pop(s, t, L(1, 3.4), (CX, 1110), "暮らしは楽にならない？", F(SK, 76), GOLD)
    @scene(L(2) - 0.2, L(4) - 0.2)
    def b2(s, t):
        pop(s, t, L(2, 0.3), (CX, 420), "理由のひとつ：円安", F(SK, 80), GOLD)
        pop(s, t, L(3, 0.2), (CX, 600), "1ドル 100円 → 150円", F(SK, 70), WHITE)
        pop(s, t, L(3, 2.4), (CX, 770), "海外で売った 100ドルは", F(SK, 62), DIM)
        pop(s, t, L(3, 4.0), (CX, 920), "1万円 → 1万5千円", F(SK, 86), GOLD)
    @scene(L(4) - 0.2, L(7) - 0.2)
    def b3(s, t):
        box(s, t, L(4, 0.0), [120, 400, W - 120, 640], "企業\n円安で利益 ↑　追い風", F(SK, 60), GOLD, fill=(40, 32, 22))
        box(s, t, L(5, 0.4), [120, 720, W - 120, 960], "家計\n輸入品が値上がり", F(SK, 60), PINK)
        pop(s, t, L(5, 2.4), (CX, 1040), "ガソリン・小麦・エネルギー", F(GB, 44), DIM)
        pop(s, t, L(6, 0.6), (CX, 1170), "同じ円安が、向かい風に", F(SK, 66), PINK)
    @scene(L(7) - 0.2, L(9) - 0.2)
    def b4(s, t):
        pop(s, t, L(7, 0.1), (CX, 400), "企業の利益と実質賃金", F(SK, 64), WHITE)
        x0, x1, y0, y1 = 140, 960, 520, 1060; d = ImageDraw.Draw(s); pa = prog(t, L(7, 0.2), 0.4); A = int(255 * pa)
        d.line([(x0, y1), (x1, y1)], fill=DIM + (A,), width=3); d.line([(x0, y0), (x0, y1)], fill=DIM + (A,), width=3)
        d.text((x0, y1 + 34), "1997", font=F(GM, 30), fill=DIM + (A,), anchor="mm"); d.text((x1, y1 + 34), "2023", font=F(GM, 30), fill=DIM + (A,), anchor="mm")
        u = prog(t, L(7, 0.8), 4.5)
        def prof(v): return 0.25 + 0.6 * v ** 1.6 - 0.12 * math.exp(-((v - 0.45) / 0.05) ** 2) + 0.02 * math.sin(v * 23)
        def wage(v): return 0.25 - 0.06 * v + 0.012 * math.sin(v * 17)
        for f, c in ((wage, PINK), (prof, GOLD)):
            pts = [(x0 + (x1 - x0) * k / 200, y1 - (y1 - y0) * f(k / 200)) for k in range(int(200 * u) + 1)]
            if len(pts) > 1: d.line(pts, fill=c + (255,), width=8, joint="curve")
        pop(s, t, L(7, 3.0), (x1, y1 - (y1 - y0) * 0.86 - 40), "企業の利益", F(GB, 40), GOLD, anchor="rm")
        pop(s, t, L(7, 3.0), (x1, y1 - (y1 - y0) * 0.19 + 44), "実質賃金", F(GB, 40), PINK, anchor="rm")
        pop(s, t, L(8, 1.2), (CX, 1180), "数字と体感のズレ", F(SK, 84), GOLD)
        note(s, "※傾向を示すイメージ図", pa)
    @scene(L(9) - 0.2, L(10) - 0.1, 7)
    def b5(s, t):
        pop(s, t, L(9, 0.2), (CX, 640), "そのズレを", F(SK, 80), WHITE, dur=0.6)
        pop(s, t, L(9, 1.4), (CX, 780), "どう感じていたのか", F(SK, 80), WHITE, dur=0.6)
        pop(s, t, L(9, 3.6), (CX, 980), "大事な「記憶」が", F(SK, 84), GOLD, dur=0.6)
        pop(s, t, L(9, 4.6), (CX, 1100), "あるのかもしれない", F(SK, 70), GOLD, dur=0.6)

@scene(L(N) - 0.1, TOTAL)
def endc(s, t):
    pop(s, t, L(N, 0.0), (CX, 640), "続きは本編で", F(SK, 96), GOLD, dur=0.5)
    pop(s, t, L(N, 0.4), (CX, 820), "日本は本当に", F(SK, 70), WHITE, dur=0.5)
    pop(s, t, L(N, 0.6), (CX, 920), "「輸出大国」だったのか", F(SK, 70), WHITE, dur=0.5)
    pop(s, t, L(N, 0.9), (CX, 1060), "（28分の解説）", F(GM, 40), DIM, dur=0.5)

def wrap(s, n=19):
    import re
    ph = [p for p in re.split(r"(?<=[、。？…])|(?<=」は)(?![、。])|(?<=」を)(?![、。])", s) if p]
    out = [""]
    for p in ph:
        while len(p) > n:
            if out[-1]: out.append("")
            out[-1] = p[:n]; p = p[n:]; out.append("")
        if len(out[-1]) + len(p) <= n: out[-1] += p
        else: out.append(p)
    return [o for o in out if o]
def captions(s, t):
    d = ImageDraw.Draw(s)
    txt(s, (CX, 250), TOPIC, F(SB, 40), DIM, a=0.95)
    for i in range(1, N + 1):
        a = min(prog(t, L(i) - 0.08, 0.15), 1 - prog(t, E(i) + 0.1, 0.15))
        if a <= 0: continue
        name, col = SPK[LN[i - 1][0]]; rows = wrap(LN[i - 1][1]); lh = 64; y0 = 1410 - lh * (len(rows) - 1)
        bw = max(tw(r, F(GB, 48)) for r in rows) + 70
        d.rounded_rectangle([CX - bw / 2, y0 - 46, CX + bw / 2, y0 + lh * (len(rows) - 1) + 42], radius=14, fill=(0, 0, 0, int(150 * a)))
        nx = CX - bw / 2
        d.rounded_rectangle([nx, y0 - 98, nx + tw(name, F(GB, 36)) + 40, y0 - 52], radius=10, fill=col + (int(235 * a),))
        d.text((nx + 20, y0 - 75), name, font=F(GB, 36), fill=(20, 20, 24, int(255 * a)), anchor="lm")
        for k, r in enumerate(rows):
            d.text((CX, y0 + k * lh), r, font=F(GB, 48), fill=WHITE + (int(255 * a),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))

def frame(t):
    im = None
    for a, b, ph, fn in SC:
        if ph and a - 0.4 <= t <= b + 0.4:
            al = win(t, a - 0.2, b + 0.2, 0.4, 0.4)
            if al > 0:
                p = photo(ph, t, a, b); im = p if al >= 1 and im is None else Image.blend(im or BGS[int(t * 10) % 4].copy(), p, al)
    im = im or BGS[int(t * 10) % 4].copy()
    for a, b, ph, fn in SC:
        if a - 0.4 <= t <= b + 0.4:
            al = win(t, a - 0.2, b + 0.2)
            if al > 0:
                s = lay(); fn(s, t)
                if fn.__name__ != "endc":
                    sm = s.resize((int(W * 0.88), int(H * 0.88)), Image.BILINEAR); s = lay(); s.alpha_composite(sm, (int(W * 0.06), 70))
                im.alpha_composite(mul(s, al))
    top = lay(); captions(top, t); im.alpha_composite(top)
    f = min(prog(t, 0, 0.3), 1 - prog(t, TOTAL - 0.6, 0.6))
    if f < 1: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, f)
    return im.convert("RGB")

SE = {"s1": [("jingle", 0.0, 0.5), ("pop", L(2, 2.4), 0.5), ("pop", L(4, 0.6), 0.6), ("bar", L(6, 0.2), 0.5), ("pop", L(8, 0.2), 0.4),
             ("afterglow", L(9) - 0.3, 0.45), ("ending", L(N, 0.0), 0.5)],
      "s2": [("news", 0.1, 0.5), ("pop", L(3, 4.8), 0.5), ("pop", L(4, 0.0), 0.5), ("pop", L(5, 0.4), 0.5), ("bar", L(7, 0.8), 0.45),
             ("afterglow", L(9) - 0.3, 0.45), ("ending", L(N, 0.0), 0.5)]}[S]

if __name__ == "__main__":
    json.dump({"T": T, "TOTAL": TOTAL, "SE": SE}, open(f"{S}_timing.json", "w"))
    print("TOTAL", round(TOTAL, 1))
    if "--preview" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
        sheet = Image.new("RGB", (360 * len(ts), 640))
        for k, x in enumerate(ts): sheet.paste(frame(x).resize((360, 640)), (360 * k, 0))
        sheet.save(f"prev_{S}.png"); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", f"{S}_video.mp4"], stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("ALLDONE")
