import subprocess, os, sys

R = "/home/user/-yatai-tracker-mvp/schumann_short"
V = f"{R}/動画"; F = f"{R}/図"; T = f"{R}/文字"
A = "/tmp/claude-0/audio"
W = "/tmp/claude-0/seg"; os.makedirs(W, exist_ok=True)
FPS = 30
TOTAL = 69.5
PERSON = sys.argv[1] if len(sys.argv) > 1 else None  # still image for scene 5 (Ken Burns) or None -> old video

def run(args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args)
    if r.returncode: raise SystemExit("ffmpeg failed: " + " ".join(args[-3:]))

FIT = "scale=-2:1920:flags=lanczos,crop=1080:1920"
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]

def txt_chain(base, texts, dur):
    """overlay transparent text PNGs with fade; texts = [(png, t0, t1)] relative to segment."""
    inputs, chain, last = [], base, "[v0]"
    for i, (png, a, b) in enumerate(texts):
        inputs += ["-loop", "1", "-t", str(dur), "-i", png]
        chain += f";[{i+1}:v]format=rgba,fade=t=in:st={a}:d=0.35:alpha=1,fade=t=out:st={b-0.35}:d=0.35:alpha=1[t{i}];{last}[t{i}]overlay=0:0[v{i+1}]"
        last = f"[v{i+1}]"
    return inputs, chain, last

def video_seg(name, src, start, dur, src_use=None, texts=(), zoom=False):
    """src_use: seconds of source to stretch over dur (slow motion)."""
    use = src_use or dur
    factor = dur / use
    base = f"[0:v]trim=0:{use},setpts=(PTS-STARTPTS)*{factor:.4f},fps={FPS},{FIT}"
    if zoom:
        base += f",zoompan=z='1+0.04*on/({dur*FPS})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps={FPS}"
    base += ",setsar=1[v0]"
    ti, chain, last = txt_chain(base, texts, dur)
    run(["-i", src] + ti + ["-filter_complex", chain, "-map", last, "-t", str(dur)] + ENC + [f"{W}/{name}.mp4"])

def still_seg(name, frames, dur, texts=(), kb=False):
    """frames = [(png, t0)] crossfaded diagram build-up; kb = slow zoom (for photos)."""
    ins, chain = [], ""
    for i, (png, t0) in enumerate(frames):
        ins += ["-loop", "1", "-t", str(dur), "-i", png]
    if kb:
        chain = (f"[0:v]scale=2160:-2,crop=2160:3840,zoompan=z='1.0+0.06*on/({dur*FPS})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                 f":d=1:s=1080x1920:fps={FPS},setsar=1[v0]")
    else:
        chain = f"[0:v]scale=1080:1920,fps={FPS},setsar=1,format=yuv420p[v0]"
        for i, (png, t0) in enumerate(frames[1:], 1):
            chain += f";[{i}:v]scale=1080:1920,fps={FPS},format=rgba,fade=t=in:st={t0}:d=0.4:alpha=1[f{i}];[v{i-1}][f{i}]overlay=0:0[v{i}]"
        if len(frames) > 1:
            chain = chain.replace(f"[v{len(frames)-1}]", "[vb]", ) if False else chain
    last = f"[v{len(frames)-1}]" if not kb else "[v0]"
    # texts
    n = len(frames)
    for j, (png, a, b) in enumerate(texts):
        ins += ["-loop", "1", "-t", str(dur), "-i", png]
        chain += f";[{n+j}:v]format=rgba,fade=t=in:st={a}:d=0.35:alpha=1,fade=t=out:st={b-0.35}:d=0.35:alpha=1[t{j}];{last}[t{j}]overlay=0:0[w{j}]"
        last = f"[w{j}]"
    run(ins + ["-filter_complex", chain, "-map", last, "-t", str(dur)] + ENC + [f"{W}/{name}.mp4"])

# ---- timeline (absolute seconds) ----
cuts = [0.0, 8.72, 14.36, 18.0, 24.61, 27.1, 31.01, 36.3, 41.85, 51.7, 55.8, 60.25, TOTAL]
d = [round(cuts[i+1] - cuts[i], 3) for i in range(len(cuts) - 1)]

video_seg("01", f"{V}/00_夜の地球.mp4", 0, d[0], src_use=6.0, texts=[(f"{T}/T1_地球の鼓動.png", 0.8, d[0] - 0.2)])
video_seg("02", f"{V}/09_雲の中の雷.mp4", 0, d[1], src_use=min(6.0, d[1]), texts=[(f"{T}/T2_オカルトではなく物理現象.png", 0.3, d[1] - 0.2)])
video_seg("03", f"{V}/14_稲妻.mp4", 0, d[2])
still_seg("04", [(f"{F}/A1_断面_雷.png", 0), (f"{F}/A2_断面_反射.png", 19.9 - 18.0), (f"{F}/A3_断面_共振_シューマン共鳴.png", 20.85 - 18.0)], d[3])
still_seg("05", [(f"{F}/B_周波数グラフ.png", 0)], d[4])
video_seg("06", f"{V}/28_光の波.mp4", 0, d[5], texts=[(f"{T}/T3_約7.83Hz.png", 0.1, d[5] - 0.1)])
still_seg("07", [(f"{F}/D_脳波の周波数帯.png", 0)], d[6])
if PERSON:
    still_seg("08", [(PERSON, 0)], d[7], kb=True, texts=[(f"{T}/T4_リラックス時の脳波と近い.png", 0.4, d[7] - 0.2)])
else:
    video_seg("08", f"{V}/場面5_目を閉じて休む人.mp4", 0, d[7], texts=[(f"{T}/T4_リラックス時の脳波と近い.png", 0.4, d[7] - 0.2)])
video_seg("09", f"{V}/42_霧の森.mp4", 0, d[8], src_use=6.0, texts=[(f"{F}/E_分かっていること_透過.png", 0.3, d[8] - 0.1)])
video_seg("10", f"{V}/52_街明かりが増える地球.mp4", 0, d[9], texts=[(f"{T}/T5_生まれるずっと前から.png", 1.0, d[9] - 0.1)])
still_seg("11", [(f"{F}/F1_波の比較.png", 0), (f"{F}/F2_波の比較_似ている.png", 58.8 - 55.8)], d[10])
video_seg("12", f"{V}/60_朝日.mp4", 0, d[11], src_use=6.0, texts=[(f"{T}/T6b_世界の見え方_上寄せ.png", 1.2, d[11] - 0.05)])

with open(f"{W}/list.txt", "w") as fh:
    for i in range(1, 13): fh.write(f"file '{W}/{i:02d}.mp4'\n")
run(["-f", "concat", "-safe", "0", "-i", f"{W}/list.txt", "-c", "copy", f"{W}/video.mp4"])
print("segments", d)
