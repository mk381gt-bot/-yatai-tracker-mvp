import math, os, json

OUT = "/home/user/-yatai-tracker-mvp/schumann_short"
B = "/tmp/claude-0/build"
CYAN = "#62d6ff"; GOLD = "#ffc95e"; GRAY = "#9aa6bf"; WHITE = "#ffffff"

CSS = f"""
@font-face{{font-family:N;src:url(file://{B}/noto-sans-jp-japanese-400-normal.woff2);font-weight:400}}
@font-face{{font-family:N;src:url(file://{B}/noto-sans-jp-japanese-700-normal.woff2);font-weight:700}}
@font-face{{font-family:N;src:url(file://{B}/noto-sans-jp-japanese-900-normal.woff2);font-weight:900}}
html,body{{margin:0;padding:0}}
body{{width:1080px;height:1920px;font-family:N;color:#fff;overflow:hidden;position:relative}}
.bg{{background:radial-gradient(ellipse 120% 70% at 50% 32%,#14284f 0%,#081129 55%,#03060f 100%)}}
svg text{{font-family:N}}
"""

jobs = []

def page(name, body, transparent=False, bgimg=None):
    style = ""
    cls = "" if transparent else "bg"
    if bgimg:
        style = f"background:url(file://{bgimg}) center/cover"
        cls = ""
    html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body class='{cls}' style='{style}'>{body}</body></html>"
    p = f"{B}/{name.replace('/', '_')}.html"
    open(p, "w").write(html)
    jobs.append({"html": p, "png": f"{OUT}/{name}.png", "transparent": transparent})

def svg(inner):
    return f"""<svg width="1080" height="1920" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
<defs>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="tglow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="14" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="iono" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7b5cff" stop-opacity="0.05"/><stop offset="1" stop-color="#8f7bff" stop-opacity="0.75"/></linearGradient>
<linearGradient id="earth" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f8f6a"/><stop offset="1" stop-color="#0c2a22" stop-opacity="0"/></linearGradient>
<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0.45"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>
<marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{CYAN}"/></marker>
</defs>{inner}</svg>"""

def T(x, y, s, txt, fill=WHITE, w=700, anchor="middle", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{s}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}" {extra}>{txt}</text>'

# ---------- A: 地表と電離層の断面 (3 frames) ----------
IY1, IY2 = 400, 470   # ionosphere band
GY = 1150             # ground top
def cavity(step):
    s = ""
    if step < 3:
        s += T(540, 250, 72, "地表と電離層のあいだ", w=900)
    else:
        s += T(540, 250, 104, "シューマン共鳴", fill=GOLD, w=900, extra='filter="url(#tglow)"')
    s += T(540, 320, 36, "雷が生んだ電磁波が、ここを行き来する", fill=GRAY, w=400)
    # ionosphere
    s += f'<rect x="0" y="{IY1}" width="1080" height="{IY2-IY1}" fill="url(#iono)"/>'
    s += f'<line x1="0" y1="{IY2}" x2="1080" y2="{IY2}" stroke="#b3a6ff" stroke-width="4"/>'
    s += T(60, IY2 - 18, 50, "電離層", fill="#ffffff", w=900, anchor="start")
    s += T(230, IY2 - 22, 30, "上空の、電気を帯びた層", fill="#e2dcff", w=400, anchor="start")
    # ground
    s += f'<rect x="0" y="{GY}" width="1080" height="120" fill="url(#earth)"/>'
    s += f'<line x1="0" y1="{GY}" x2="1080" y2="{GY}" stroke="#57d39c" stroke-width="4"/>'
    s += T(1010, GY - 26, 50, "地表", fill="#7ff0bd", w=900, anchor="end")
    cx, cy = 190, 930
    if step >= 2:
        # zigzag reflections
        pts = [(cx - 30, GY)]
        top, bot = IY2 + 10, GY - 10
        xs = [330, 500, 670, 840, 1010]
        ys = [top, bot, top, bot, top]
        d = f"M{pts[0][0]},{pts[0][1]} " + " ".join(f"L{x},{y}" for x, y in zip(xs, ys))
        op = "0.35" if step == 3 else "1"
        s += f'<path d="{d}" fill="none" stroke="{CYAN}" stroke-width="7" stroke-linejoin="round" opacity="{op}" filter="url(#glow)" stroke-dasharray="0" marker-end="url(#arr)"/>'
        if step == 2:
            for x, y in zip(xs[:-1], ys[:-1]):
                s += f'<circle cx="{x}" cy="{y}" r="14" fill="{CYAN}" filter="url(#glow)"/>'
            s += f'<rect x="590" y="760" width="250" height="96" rx="48" fill="#062437" stroke="{CYAN}" stroke-width="3"/>'
            s += T(715, 826, 54, "反射", fill=CYAN, w=900)
    if step == 3:
        mid, amp = (IY2 + GY) / 2, 210
        for ph, opac in ((0, 1), (math.pi, 0.45)):
            p = []
            for i in range(0, 1081, 6):
                p.append(f"{i},{mid + amp*math.sin(2*math.pi*i/1080*1.5 + ph):.1f}")
            s += f'<polyline points="{" ".join(p)}" fill="none" stroke="{GOLD}" stroke-width="9" opacity="{opac}" filter="url(#glow)"/>'
        s += f'<rect x="680" y="{mid-48}" width="250" height="96" rx="48" fill="#2e2206" stroke="{GOLD}" stroke-width="3"/>'
        s += T(805, mid + 18, 54, "共振", fill=GOLD, w=900)
    # cloud + lightning
    s += f'<g opacity="0.9"><ellipse cx="{cx}" cy="{cy}" rx="110" ry="42" fill="#5d6a86"/><ellipse cx="{cx-50}" cy="{cy-28}" rx="62" ry="44" fill="#6f7c98"/><ellipse cx="{cx+40}" cy="{cy-36}" rx="70" ry="50" fill="#7b88a4"/></g>'
    s += f'<polyline points="{cx},{cy+30} {cx-28},{cy+110} {cx+8},{cy+110} {cx-30},{GY}" fill="none" stroke="#fff6a8" stroke-width="10" stroke-linejoin="round" filter="url(#glow)"/>'
    s += T(cx - 30, GY + 62, 40, "雷の放電", fill="#fff6a8", w=700)
    return svg(s)

page("図/A1_断面_雷", cavity(1))
page("図/A2_断面_反射", cavity(2))
page("図/A3_断面_共振_シューマン共鳴", cavity(3))

# ---------- B: 周波数グラフ ----------
def freq():
    s = T(540, 250, 72, "シューマン共鳴の周波数", w=900)
    s += T(540, 320, 36, "地球が「よく響く」周波数の山", fill=GRAY, w=400)
    X0, X1, Y0, Y1 = 110, 1000, 470, 1080  # plot box (Y1 = baseline)
    fmax = 40
    fx = lambda f: X0 + (X1 - X0) * f / fmax
    peaks = [(7.83, 1.0), (14.3, 0.72), (20.8, 0.55), (27.3, 0.42), (33.8, 0.33)]
    H = Y1 - Y0 - 60
    def val(f):
        v = 0.04
        for c, a in peaks:
            g = 1.1
            v += a * g * g / ((f - c) ** 2 + g * g)
        return v
    pts = [(fx(f / 10), Y1 - H * min(val(f / 10), 1.05)) for f in range(0, fmax * 10 + 1)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    s += f'<polygon points="{X0},{Y1} {line} {X1},{Y1}" fill="url(#fill)"/>'
    s += f'<polyline points="{line}" fill="none" stroke="{CYAN}" stroke-width="6" stroke-linejoin="round" filter="url(#glow)"/>'
    s += f'<line x1="{X0}" y1="{Y1}" x2="{X1}" y2="{Y1}" stroke="#fff" stroke-width="3"/>'
    for f in (0, 10, 20, 30, 40):
        s += f'<line x1="{fx(f)}" y1="{Y1}" x2="{fx(f)}" y2="{Y1+14}" stroke="#fff" stroke-width="3"/>'
        s += T(fx(f), Y1 + 56, 34, str(f), fill=GRAY, w=400)
    s += T(X1, Y1 + 112, 34, "周波数（Hz）", fill=GRAY, w=400, anchor="end")
    for c, a in peaks[1:]:
        s += T(fx(c), Y1 - H * val(c) - 26, 36, str(c), w=700)
    # fundamental
    c = 7.83; y = Y1 - H * val(c)
    s += f'<line x1="{fx(c)}" y1="{y-10}" x2="{fx(c)}" y2="{Y1}" stroke="{GOLD}" stroke-width="3" stroke-dasharray="10 8"/>'
    s += f'<circle cx="{fx(c)}" cy="{y}" r="14" fill="{GOLD}" filter="url(#glow)"/>'
    s += T(fx(c) + 34, y - 64, 64, "7.83", fill=GOLD, w=900, anchor="start")
    s += f'<rect x="{fx(c)+34}" y="{y-40}" width="130" height="58" rx="29" fill="{GOLD}"/>'
    s += T(fx(c) + 99, y + 2, 34, "基本", fill="#1a1200", w=900)
    s += T(540, 1270, 28, "※ 概念図です。山の高さや位置は、時間や場所で少し変わります", fill=GRAY, w=400)
    return svg(s)
page("図/B_周波数グラフ", freq())

# ---------- D: 脳波の周波数帯 ----------
def brain():
    s = T(540, 250, 72, "脳波の周波数帯", w=900)
    s += T(540, 320, 36, "脳のリズムも、周波数で分けられる", fill=GRAY, w=400)
    X0, X1 = 90, 990; fmax = 20
    fx = lambda f: X0 + (X1 - X0) * f / fmax
    Y0, Y1 = 620, 900
    bands = [("δ波", 0.5, 4, "#4a5570", 0.55), ("θ波", 4, 8, "#1f9e8f", 1), ("α波", 8, 13, "#2f7fd6", 1), ("β波", 13, 20, "#4a5570", 0.55)]
    for name, a, b, col, op in bands:
        s += f'<rect x="{fx(a)+3}" y="{Y0}" width="{fx(b)-fx(a)-6}" height="{Y1-Y0}" rx="18" fill="{col}" opacity="{op}"/>'
        s += T((fx(a) + fx(b)) / 2, (Y0 + Y1) / 2 + 22, 60 if op == 1 else 44, name, w=900, fill=WHITE if op == 1 else "#c3cbe0")
    s += f'<line x1="{X0}" y1="{Y1+30}" x2="{X1}" y2="{Y1+30}" stroke="#fff" stroke-width="3"/>'
    for f in (0, 4, 8, 13, 20):
        s += f'<line x1="{fx(f)}" y1="{Y1+30}" x2="{fx(f)}" y2="{Y1+44}" stroke="#fff" stroke-width="3"/>'
        s += T(fx(f), Y1 + 88, 36, str(f) if f < 20 else "…", fill=GRAY if f not in (4, 8, 13) else WHITE, w=700)
    s += T(X1, Y1 + 140, 32, "周波数（Hz）", fill=GRAY, w=400, anchor="end")
    # 7.83 line
    x = fx(7.83)
    s += f'<line x1="{x}" y1="{Y0-90}" x2="{x}" y2="{Y1+30}" stroke="{GOLD}" stroke-width="7" filter="url(#glow)"/>'
    s += T(x, Y0 - 160, 64, "7.83Hz", fill=GOLD, w=900)
    s += T(x, Y0 - 108, 32, "地球のリズム", fill=GOLD, w=700)
    # legend
    s += f'<rect x="90" y="1100" width="24" height="24" rx="6" fill="#1f9e8f"/>'
    s += T(130, 1123, 36, "θ波：うとうと・深いリラックス", anchor="start", w=700)
    s += f'<rect x="90" y="1162" width="24" height="24" rx="6" fill="#2f7fd6"/>'
    s += T(130, 1185, 36, "α波：目を閉じて落ち着いたとき", anchor="start", w=700)
    s += T(540, 1270, 28, "※ 帯域の区切りは、資料によって少し異なります", fill=GRAY, w=400)
    return svg(s)
page("図/D_脳波の周波数帯", brain())

# ---------- E: 分かっていること／まだ分かっていないこと ----------
def table(bgimg=None, transparent=False):
    card = "background:rgba(4,10,26,0.78);border-radius:36px;padding:44px 52px;margin:0 60px 40px;"
    li = "font-size:42px;font-weight:700;line-height:1.5;margin:18px 0 0;padding-left:1.1em;text-indent:-1.1em"
    known = ["雷の電磁波が、<br>地表と電離層のあいだで共振", "基本の周波数は、約7.83Hz", "リラックスしたときの脳波と、<br>近い帯域にある"]
    h = "<div style='position:absolute;top:170px;left:0;right:0'>"
    h += f"<div style='{card}border:3px solid {CYAN}'>"
    h += f"<div style='font-size:58px;font-weight:900;color:{CYAN}'>分かっていること</div>"
    h += "".join(f"<p style='{li}'>✓ {k}</p>" for k in known) + "</div>"
    h += f"<div style='{card}border:3px solid {GOLD}'>"
    h += f"<div style='font-size:58px;font-weight:900;color:{GOLD}'>まだ分かっていないこと</div>"
    h += f"<p style='{li}'>？ この共鳴が、<br><span style='color:{GOLD}'>私たちの心や体に<br>直接どう影響しているのか</span></p></div>"
    h += "</div>"
    return h
page("図/E_分かっていること_背景あり", table())
page("図/E_分かっていること_透過", table(), transparent=True)

# ---------- F: 波の比較 ----------
def compare(final):
    s = T(540, 250, 72, "1秒間のリズムを比べると", w=900)
    X0, X1 = 90, 990
    def wave(yc, amp, fn):
        return " ".join(f"{X0 + (X1-X0)*t:.1f},{yc - amp*fn(t):.1f}" for t in [i/900 for i in range(901)])
    s += T(X0, 400, 46, "地球のリズム", fill=CYAN, w=900, anchor="start")
    s += T(X1, 400, 40, "約7.83Hz", fill=CYAN, w=700, anchor="end")
    s += f'<polyline points="{wave(540, 95, lambda t: math.sin(2*math.pi*7.83*t))}" fill="none" stroke="{CYAN}" stroke-width="7" filter="url(#glow)"/>'
    s += T(X0, 750, 46, "脳のリズム", fill=GOLD, w=900, anchor="start")
    s += T(X0 + 250, 750, 30, "（リラックス時）", fill=GOLD, w=400, anchor="start")
    s += T(X1, 750, 40, "約8Hz前後", fill=GOLD, w=700, anchor="end")
    fn = lambda t: (0.85 + 0.15*math.sin(2*math.pi*1.3*t + 0.4)) * math.sin(2*math.pi*8.1*t + 0.25*math.sin(2*math.pi*2.2*t)) + 0.12*math.sin(2*math.pi*21*t + 1)
    s += f'<polyline points="{wave(890, 95, fn)}" fill="none" stroke="{GOLD}" stroke-width="7" filter="url(#glow)"/>'
    s += f'<line x1="{X0}" y1="1050" x2="{X1}" y2="1050" stroke="#fff" stroke-width="3" marker-end=""/>'
    for x, lab in ((X0, "0秒"), (X1, "1秒")):
        s += f'<line x1="{x}" y1="1036" x2="{x}" y2="1064" stroke="#fff" stroke-width="3"/>'
        s += T(x, 1110, 34, lab, fill=GRAY, w=400)
    if final:
        s += T(540, 1270, 120, "似ている", w=900, extra='filter="url(#tglow)"')
    return svg(s)
page("図/F1_波の比較", compare(False))
page("図/F2_波の比較_似ている", compare(True))

# ---------- text overlays (transparent) ----------
def overlay(lines, top=330, sub=None, big_first=False):
    sh = "text-shadow:0 0 24px rgba(0,0,0,.9),0 4px 12px rgba(0,0,0,.9)"
    h = f"<div style='position:absolute;top:{top}px;left:40px;right:40px;text-align:center;{sh}'>"
    for i, (t, size, col) in enumerate(lines):
        h += f"<div style='font-size:{size}px;font-weight:900;color:{col};line-height:1.3'>{t}</div>"
    return h + "</div>"
page("文字/T1_地球の鼓動", overlay([("地球の鼓動", 130, WHITE)]), transparent=True)
page("文字/T2_オカルトではなく物理現象", overlay([("オカルトではなく、", 92, WHITE), ("物理現象", 120, CYAN)]), transparent=True)
page("文字/T3_約7.83Hz", overlay([("約7.83Hz", 150, GOLD), ("1秒間に、約8回のゆれ", 66, WHITE)]), transparent=True)
page("文字/T4_リラックス時の脳波と近い", overlay([("深くリラックスした", 80, WHITE), ("脳波と、とても近い", 92, GOLD)]), transparent=True)
page("文字/T5_生まれるずっと前から", overlay([("私たちが生まれる、", 84, WHITE), ("ずっと前から。", 110, GOLD)]), transparent=True)
page("文字/T6_世界の見え方", overlay([("少しだけ、", 80, WHITE), ("世界の見え方が", 100, WHITE), ("変わりませんか？", 100, GOLD)], top=300), transparent=True)
page("文字/T6b_世界の見え方_上寄せ", overlay([("少しだけ、", 80, WHITE), ("世界の見え方が", 100, WHITE), ("変わりませんか？", 100, GOLD)], top=150), transparent=True)

json.dump(jobs, open(f"{B}/jobs.json", "w"), ensure_ascii=False)
print(len(jobs))
