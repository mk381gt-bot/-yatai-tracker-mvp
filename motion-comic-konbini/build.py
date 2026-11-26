"""Motion comic builder: panels + dialogue audio -> 1080x1920 mp4."""
import subprocess, json, math, os, sys
import vcap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/ipafont-gothic/ipag.ttf"
OUT = os.path.join(D, "konbini.mp4")

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))

# panel: image, lines [(id, speaker, text, pause_before)], lead, tail, motion
# motion: (zoom_start, zoom_end, cx_start, cx_end, cy_start, cy_end)  centers in 0..1
P = [
    ("p1", [], 0.0, 3.0, (1.00, 1.12, .5, .5, .5, .55)),
    ("p2", [("01", "S", "コンビニ行かない？", 0.3), ("02", "B", "いいけど。\n何買うの？", 0.4)], 0.2, 0.7, (1.05, 1.15, .45, .45, .4, .4)),
    ("p3", [("03", "S", "肉まん", 0.2), ("04", "B", "あー、いいね。\n俺、おでん", 0.4)], 0.2, 0.7, (1.10, 1.10, .40, .60, .5, .5)),
    ("p4", [("05", "S", "あと、アイスも", 0.2), ("06", "B", "肉まん食べて、\nアイス？", 0.4)], 0.2, 0.8, (1.05, 1.15, .5, .45, .45, .4)),
    ("p5", [("07", "S", "あったかいのと\n冷たいの、\n交互に食べるの", 0.3), ("08", "B", "じゃあ俺も\nアイス買おうかな", 0.5)], 0.2, 0.8, (1.00, 1.15, .5, .5, .5, .45)),
    ("p6", [("09", "S", "……寒そう", 1.0), ("10", "B", "寒いね", 0.6)], 0.0, 1.2, (1.15, 1.15, .40, .60, .5, .5)),
    ("p7", [("11", "S", "やめよっか", 1.2), ("12", "B", "うん", 0.5)], 0.0, 1.5, (1.15, 1.05, .5, .5, .40, .55)),
    ("p8", [("13", "S", "……アイス\n食べたい", 1.5), ("14", "B", "わかる", 0.8)], 0.0, 4.0, (1.08, 1.00, .5, .5, .5, .5)),
]

# top y of each caption (per panel, per line) chosen to keep faces clear
POS = {"p2": [860, 1000], "p3": [1050, 1000], "p4": [1050, 150], "p5": [1150, 640],
       "p6": [300, 520], "p7": [220, 300], "p8": [1130, 1130]}

# slight tilt per caption (degrees, + = counter-clockwise); varied so it feels hand-placed
TILT = {("p2", 0): 6, ("p2", 1): -4, ("p3", 0): 4, ("p3", 1): -7, ("p4", 0): 7, ("p4", 1): -5,
        ("p5", 0): 5, ("p5", 1): -6, ("p6", 0): 8, ("p6", 1): -6, ("p7", 0): 4, ("p7", 1): -8,
        ("p8", 0): 6, ("p8", 1): -9}

def load(name):
    im = Image.open(os.path.join(D, "panels", name + ".png")).convert("RGB")
    s = max(W / im.width, H / im.height)
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)

def frame_bg(im, z, cx, cy):
    cw, ch = W / z, H / z
    x0 = min(max(cx * im.width - cw / 2, 0), im.width - cw)
    y0 = min(max(cy * im.height - ch / 2, 0), im.height - ch)
    return im.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)

def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(t, 0), 1))

FNT = ImageFont.truetype(FONT, 62)

def bubble(text, speaker):
    lines = text.split("\n")
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    bw = max(d.textlength(l, font=FNT) for l in lines)
    lh = 80
    pw, ph = int(bw + 110), int(lh * len(lines) + 90)
    img = Image.new("RGBA", (pw + 40, ph + 70), (0, 0, 0, 0))
    g = ImageDraw.Draw(img)
    # tail toward speaker side (sister left, brother right)
    if speaker == "S":
        tail = [(pw * .30, ph - 10), (pw * .18, ph + 60), (pw * .45, ph - 10)]
    else:
        tail = [(pw * .55, ph - 10), (pw * .82, ph + 60), (pw * .70, ph - 10)]
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sg = ImageDraw.Draw(shadow)
    sg.ellipse((14, 14, pw + 14, ph + 14), fill=(0, 0, 0, 90))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    g.polygon(tail, fill="white", outline="black")
    g.ellipse((4, 4, pw, ph), fill="white", outline="black", width=5)
    g.polygon([(x, y - 8) for x, y in tail[:1]] + [tail[1]] + [(x, y - 8) for x, y in tail[2:]], fill="white")
    y = (ph - lh * len(lines)) / 2 + 6
    for l in lines:
        g.text(((pw - d.textlength(l, font=FNT)) / 2 + 2, y), l, font=FNT, fill=(25, 25, 25))
        y += lh
    return img

def build():
    # timeline
    tl, audio, t = [], [], 0.0
    for name, lines, lead, tail, mv in P:
        start = t
        t += lead
        evs = []
        for lid, sp, txt, pause in lines:
            t += pause
            a = os.path.join(D, "audio", lid + ".mp3")
            dd = dur(a)
            evs.append((t, sp, txt, dd))
            audio.append((t, a))
            t += dd
        t += tail
        tl.append((name, start, t, evs, mv))
    total = t + 0.3
    print("total", round(total, 2))

    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium", os.path.join(D, "_video.mp4")], stdin=subprocess.PIPE)
    end_font = ImageFont.truetype(FONT, 72)
    imgs = {n: load(n) for n, *_ in P}
    bubbles = {}
    nfr = int(total * FPS)
    XF = 0.35  # crossfade
    for f in range(nfr):
        ts = f / FPS
        idx = max(i for i, s in enumerate(tl) if s[1] <= ts or i == 0)
        def render(i):
            name, s, e, evs, (z0, z1, x0, x1, y0, y1) = tl[i]
            k = ease((ts - s) / (e - s))
            fr = frame_bg(imgs[name], z0 + (z1 - z0) * k, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k).convert("RGBA")
            for j, (et, sp, txt, dd) in enumerate(evs):
                if ts < et - 0.05:
                    continue
                top = POS[name][j]
                lay = vcap.layer(txt, "L" if sp == "S" else "R", top, ts - et + 0.05, dd, hold=3.5 if name == "p8" else 1.2, tilt=TILT.get((name, j), 5 if sp == "S" else -5))
                if lay is not None:
                    fr.alpha_composite(lay)
            return fr
        fr = render(idx)
        name, s, e, *_ = tl[idx]
        if idx > 0 and ts - s < XF:
            prev = render(idx - 1)
            fr = Image.blend(prev, fr, (ts - s) / XF)
        if ts < 0.6:
            fr = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, ts / 0.6)
        last_end = tl[-1][2]
        if ts > last_end - 2.0:
            a = min((ts - (last_end - 2.0)) / 0.8, 1)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            g = ImageDraw.Draw(ov)
            txt = "おわり"
            tw = g.textlength(txt, font=end_font)
            g.text(((W - tw) / 2, H - 330), txt, font=end_font, fill=(255, 255, 255, int(255 * a)), stroke_width=6, stroke_fill=(40, 30, 20, int(255 * a)))
            fr.alpha_composite(ov)
        if ts > total - 0.8:
            fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (ts - (total - 0.8)) / 0.8)
        proc.stdin.write(fr.convert("RGB").tobytes())
    proc.stdin.close(); proc.wait()

    # audio mix
    p6s, p6e = tl[5][1], tl[5][2]
    p7s = tl[6][1]
    inputs = ["-i", os.path.join(D, "_video.mp4"), "-stream_loop", "-1", "-i", os.path.join(D, "audio", "room.mp3"),
              "-i", os.path.join(D, "audio", "wind.mp3"), "-i", os.path.join(D, "audio", "rustle.mp3")]
    fl = [f"[1:a]volume=0.35,atrim=0:{total},afade=t=in:d=1,afade=t=out:st={total-1.5}:d=1.5[room]",
          f"[2:a]volume=0.6,afade=t=in:d=0.6,afade=t=out:st={max(p6e-p6s-0.5,0.5)}:d=1.2,adelay={int(p6s*1000)}|{int(p6s*1000)}[wind]",
          f"[3:a]volume=0.8,adelay={int((p7s+0.3)*1000)}|{int((p7s+0.3)*1000)}[rus]"]
    mix = ["[room]", "[wind]", "[rus]"]
    for i, (st, a) in enumerate(audio):
        inputs += ["-i", a]
        n = 4 + i
        ms = int(st * 1000)
        fl.append(f"[{n}:a]volume=1.6,adelay={ms}|{ms}[v{i}]")
        mix.append(f"[v{i}]")
    fl.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0,atrim=0:{total}[aout]")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[aout]",
                           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT])
    os.remove(os.path.join(D, "_video.mp4"))
    print("done", OUT)

if __name__ == "__main__":
    build()
