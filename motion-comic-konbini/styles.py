"""Caption styles (no outlines). Each returns an RGBA overlay layer for a frame."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
KLEE = f"{D}/fonts/KleeOne-SemiBold.ttf"
MARU = f"{D}/fonts/ZenMaruGothic-Bold.ttf"
W, H = 1080, 1920

VERT = {"ー": "丨", "…": "︙", "、": "︑", "。": "︒", "？": "？", "（": "︵", "）": "︶"}


def glow_text(size, draw_fn, glow=(0, 0, 0, 170), blur=10):
    """draw_fn(draw, fill) draws text; returns layer with soft glow (no hard outline)."""
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    sh = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sh), glow)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(sh)
    draw_fn(ImageDraw.Draw(base), (255, 255, 255, 255))
    return base


# ---------- A: 白い息 (breath) ----------
def breath(text, x, y, age, dur, chars_per_sec=9.0):
    """Handwritten text that types in, then drifts up and fades like white breath."""
    f = ImageFont.truetype(KLEE, 70)
    n = min(len(text.replace("\n", "")), int(age * chars_per_sec) + 1)
    life = dur + 1.4
    rise = 60 * max(age - dur, 0) / 1.4 + 10 * age
    fade = 1.0 if age < dur else max(0.0, 1 - (age - dur) / 1.4)
    blur_out = 0 if age < dur else 6 * (age - dur) / 1.4
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    def fn(d, fill):
        k = 0; yy = y - rise
        for line in text.split("\n"):
            xx = x
            for ch in line:
                if k >= n: return
                a = fill[3] * fade * min(1, (age * chars_per_sec - k) / 2 + 0.5)
                d.text((xx, yy), ch, font=f, fill=fill[:3] + (int(max(0, a)),))
                xx += d.textlength(ch, font=f); k += 1
            yy += 92
    lay = glow_text((W, H), fn, glow=(20, 10, 0, 150), blur=12)
    if blur_out: lay = lay.filter(ImageFilter.GaussianBlur(blur_out))
    return lay


# ---------- B: 縦書き (vertical edge) ----------
def vertical(text, side, top, age, color=(255, 255, 255), chars_per_sec=10.0):
    f = ImageFont.truetype(MARU, 84)
    cols = text.split("\n")
    n = int(age * chars_per_sec) + 1
    lay_w = W
    def fn(d, fill):
        k = 0
        for ci, col in enumerate(cols):
            cx = (W - 120 - ci * 100) if side == "R" else (40 + ci * 100) if False else None
            if side == "L":
                cx = 50 + (len(cols) - 1 - ci) * 100
            else:
                cx = W - 140 - ci * 100
            yy = top
            for ch in col:
                if k >= n: return
                g = VERT.get(ch, ch)
                d.text((cx, yy), g, font=f, fill=fill)
                yy += 92; k += 1
    return glow_text((W, H), fn, glow=(0, 0, 0, 190), blur=9)


# ---------- C: すりガラス (frosted glass) ----------
def frosted(bg, text, x, y, age, tint=(255, 245, 235)):
    f = ImageFont.truetype(MARU, 58)
    lines = text.split("\n")
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    tw = max(d0.textlength(l, font=f) for l in lines)
    pw, ph = int(tw + 80), int(76 * len(lines) + 56)
    p = min(age / 0.25, 1); e = 1 - (1 - p) ** 3
    yy = int(y + (1 - e) * 30)
    box = (int(x), yy, int(x) + pw, yy + ph)
    crop = bg.crop(box).convert("RGB").filter(ImageFilter.GaussianBlur(18))
    glass = Image.new("RGBA", (pw, ph), tint + (95,))
    crop = crop.convert("RGBA"); crop.alpha_composite(glass)
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=34, fill=int(255 * e))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(crop, box[:2], mask)
    g = ImageDraw.Draw(lay)
    ty = yy + 28
    for l in lines:
        g.text((x + (pw - g.textlength(l, font=f)) / 2, ty), l, font=f, fill=(60, 40, 30, int(255 * e)))
        ty += 76
    return lay
