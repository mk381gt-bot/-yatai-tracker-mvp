"""Vertical 'white breath' captions: handwritten vertical text that types in with the voice,
then drifts upward, blurs and fades like breath. No outline, only a soft shadow for legibility."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

D = os.path.dirname(os.path.abspath(__file__))
FONT = ImageFont.truetype(f"{D}/fonts/KleeOne-SemiBold.ttf", 76)
STEP, COLW = 86, 104
W, H = 1080, 1920
ROTATE = set("ー〜～…")
SMALL_PUNCT = set("、。")

_cache = {}


def _glyph(ch):
    if ch in _cache:
        return _cache[ch]
    s = 110
    im = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(im)
    tw = d.textlength(ch, font=FONT)
    if ch in SMALL_PUNCT:  # sits in the upper-right of the cell in vertical writing
        d.text((s / 2 - tw / 2 + 24, -20), ch, font=FONT, fill=255)
    else:
        d.text((s / 2 - tw / 2, 4), ch, font=FONT, fill=255)
    if ch in ROTATE:
        im = im.rotate(-90, resample=Image.BICUBIC)
    _cache[ch] = im
    return im


def layer(text, side, top, age, speak_dur, hold=1.2, fade=1.6, tilt=0.0):
    """side: 'L' or 'R'. top: y of first char. age: seconds since the line started."""
    cols = text.split("\n")
    total = sum(len(c) for c in cols)
    cps = total / max(speak_dur * 0.85, 0.3)
    shown = age * cps + 1
    out_t = age - (speak_dur + hold)
    if out_t > fade:
        return None
    alpha_mask = Image.new("L", (W, H), 0)
    k = 0
    for ci, col in enumerate(cols):
        cx = 40 + (len(cols) - 1 - ci) * COLW if side == "L" else W - 40 - 110 - ci * COLW
        y = top
        for ch in col:
            a = min(max(shown - k, 0), 1)
            if a > 0:
                g = _glyph(ch)
                alpha_mask.paste(Image.eval(g, lambda v, a=a: int(v * a)), (int(cx), int(y)), g)
            y += STEP
            k += 1
    rise, blur, fa = 0.0, 0.0, 1.0
    if out_t > 0:
        p = out_t / fade
        rise, blur, fa = 90 * p * p + 30 * p, 7 * p, 1 - p
    rise += 6 * min(age, speak_dur + hold) / (speak_dur + hold)  # tiny float while visible
    if tilt:
        xs = [40 + i * COLW for i in range(len(cols))] if side == "L" else [W - 150 - i * COLW for i in range(len(cols))]
        cx0 = (min(xs) + max(xs) + 110) / 2
        alpha_mask = alpha_mask.rotate(tilt, resample=Image.BICUBIC, center=(cx0, top))
    m = alpha_mask.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, rise))
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    shadow = m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.75 * fa))
    lay = Image.new("RGBA", (W, H), (30, 15, 5, 0))
    lay.putalpha(shadow)
    white = Image.new("RGBA", (W, H), (255, 252, 245, 0))
    white.putalpha(m.point(lambda v: int(v * fa)))
    lay.alpha_composite(white)
    return lay
