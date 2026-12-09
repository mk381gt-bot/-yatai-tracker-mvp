"""長尺の完成動画から区間を切り出して縦型ショート(1080x1920)を作る。
使い方: python vertical_short.py config.json [--check]
config.json 例:
{
  "source": "完成版.mp4",
  "out": "ショート.mp4",
  "top_text": ["「二度と帰ってくるな」"],          # 上テロップ（1〜2行）
  "crop": [240, 0, 1440, 880],                   # 元映像から絵として使う範囲 x,y,w,h（焼き込み字幕を避ける）
  "segments": [                                  # 元動画の秒数で指定。subs は区間内の相対秒（end 省略で区間末まで）
    {"start": 131.8, "end": 135.6, "subs": [{"t": 0, "lines": ["「もう二度と、", "帰ってくるな。」"], "color": "mom"}]}
  ],
  "end_card": {"image": "笑顔.jpg", "seconds": 4, "lines": ["最後の一行は、", "本編で。"], "bgm": "bgm.mp3"}  # 省略可
}
色: white / mom(黄) / girl(ピンク) / dj(黄) / song(水色) または [r,g,b]
--check を付けると、UIで隠れる範囲を赤く塗った確認画像 check.jpg も出す。"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
C = json.load(open(sys.argv[1], encoding="utf-8"))
SER = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
SAN = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
W, H = 1080, 1920
COL = {"white": (255, 255, 255), "mom": (255, 226, 120), "dj": (255, 226, 120), "girl": (255, 190, 200), "song": (190, 215, 255)}
TOP_Y, IMG_Y, SUB_Y, SUB_CX = 120, 420, 1110, 490   # セーフエリア内の配置
T = "tmp_short"; os.makedirs(T, exist_ok=True)
def png(path, lines, col, size, font=SAN, cx=SUB_CX, h=420):
    im = Image.new("RGBA", (W, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, size)
    for i, t in enumerate(lines):
        d.text((cx, 30 + i * (size + 30)), t, font=f, fill=col, stroke_width=7, stroke_fill=(0, 0, 0), anchor="ma")
    im.save(path)
col = lambda c: tuple(c) if isinstance(c, list) else COL.get(c, COL["white"])
png(f"{T}/top.png", C["top_text"], COL["white"], 92, SER, W // 2)
x, y, w, h = C.get("crop", [240, 0, 1440, 880]); fh = round(1080 * h / w / 2) * 2
parts, subs, t0 = [], [], 0.0
for i, s in enumerate(C["segments"]):
    d = s["end"] - s["start"]; p = f"{T}/s{i}.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["start"]), "-t", f"{d:.3f}", "-i", C["source"],
        "-af", f"afade=t=in:d=0.05,afade=t=out:st={d - 0.12:.3f}:d=0.12", "-c:v", "libx264", "-crf", "17",
        "-preset", "fast", "-r", "24", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", p], check=True)
    parts.append(p)
    for j, sb in enumerate(s.get("subs", [])):
        q = f"{T}/sub{i}_{j}.png"; png(q, sb["lines"], col(sb.get("color", "white")), sb.get("size", 60))
        subs.append((q, t0 + sb["t"], t0 + sb.get("end", d)))
    t0 += d
E = C.get("end_card")
if E:
    sec = E.get("seconds", 4); ins = ["-loop", "1", "-t", str(sec), "-i", E["image"]]
    if E.get("bgm"):
        ins += ["-ss", str(E.get("bgm_start", 20)), "-t", str(sec), "-i", E["bgm"]]
        af = f"[1:a]volume=0.35,afade=t=in:d=0.5,afade=t=out:st={sec - 1}:d=1,aresample=48000[a]"
    else:
        ins += ["-f", "lavfi", "-t", str(sec), "-i", "anullsrc=r=48000:cl=stereo"]; af = "[1:a]anull[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex",
        f"[0:v]scale=1920:1080,zoompan=z='1+0.0008*on':d=1:s=1920x1080:fps=24,fade=t=in:d=0.6[v];{af}",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ac", "2", f"{T}/end.mkv"], check=True)
    parts.append(f"{T}/end.mkv"); q = f"{T}/end.png"; png(q, E["lines"], COL["mom"], 92)
    subs.append((q, t0 + 0.3, t0 + sec + 1))
open(f"{T}/cat.txt", "w").write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/cat.txt", "-c", "copy", f"{T}/src.mkv"], check=True)
ins = ["-i", f"{T}/src.mkv", "-i", f"{T}/top.png"] + sum([["-i", s[0]] for s in subs], [])
fc = (f"[0:v]crop={w}:{h}:{x}:{y},split[c1][c2];[c1]scale=1080:{fh}[fg];[c2]scale=-2:1920,crop=1080:1920,"
      f"boxblur=30:2,eq=brightness=-0.28[bg];[bg][fg]overlay=0:{IMG_Y}[v0];[v0][1:v]overlay=0:{TOP_Y}[v1];")
last = "v1"
for k, (q, a, b) in enumerate(subs):
    fc += f"[{last}][{k + 2}:v]overlay=0:{SUB_Y}:enable='between(t,{a:.2f},{b:.2f})'[w{k}];"; last = f"w{k}"
total = t0 + (E.get("seconds", 4) if E else 0)
fc += f"[{last}]fade=t=out:st={total - 0.8:.2f}:d=0.8[vout];[0:a]loudnorm=I=-14:TP=-1.5[aout]"
subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
    "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "24", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-movflags", "+faststart", C["out"]], check=True)
print("duration", round(total, 2), "->", C["out"])
if "--check" in sys.argv:
    zones = "drawbox=x=0:y=1440:w=1080:h=480:color=red@0.35:t=fill,drawbox=x=940:y=900:w=140:h=540:color=red@0.35:t=fill,drawbox=x=0:y=0:w=1080:h=110:color=red@0.35:t=fill,scale=270:-1"
    shots = []
    for n, tt in enumerate([(a + b) / 2 for _, a, b in subs][:6]):
        o = f"{T}/chk{n}.jpg"; shots.append(o)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.2f}", "-i", C["out"], "-frames:v", "1", "-vf", zones, o], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", s] for s in shots], []) +
                   ["-filter_complex", f"hstack={len(shots)}" if len(shots) > 1 else "null", "check.jpg"], check=True)
    print("check.jpg: 字幕が赤い範囲の外にあるか確認")
