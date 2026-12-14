#!/usr/bin/env python3
"""連番フレームから「どこがどれだけ動いたか」を数値化する（元ID: VT003, VT004）

OpenCV を使わず numpy + ffmpeg だけで動く簡易版。
各フレーム間で、ブロック単位のマッチング（総当たり探索）により移動量を推定し、
フレームごとの 平均移動量・最大移動量・動いた領域の重心 を JSON に出す。
加速/減速（イージング）を数値で比べるための目安で、本格的な Optical Flow ではない。

使い方:
  python3 scripts/optical_flow.py <動画> [--fps 10] [--width 160] [--block 8] [--search 6] [-o flow.json]
"""
import argparse, json, subprocess, sys
import numpy as np


def read_frames(path, fps, width):
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip().split(",")
    w0, h0 = int(probe[0]), int(probe[1])
    h = int(round(h0 * width / w0 / 2) * 2)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={width}:{h}", "-f", "rawvideo",
         "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, width).astype(np.float32), (width, h)


def block_flow(a, b, block, search):
    H, W = a.shape
    vecs = []
    for y in range(search, H - block - search, block):
        for x in range(search, W - block - search, block):
            ref = a[y:y + block, x:x + block]
            if ref.std() < 4:  # 模様の無い所は推定しない
                continue
            best, bv = None, (0, 0)
            for dy in range(-search, search + 1):
                for dx in range(-search, search + 1):
                    c = b[y + dy:y + dy + block, x + dx:x + dx + block]
                    s = np.abs(c - ref).sum()
                    if best is None or s < best:
                        best, bv = s, (dx, dy)
            vecs.append((x + block / 2, y + block / 2, bv[0], bv[1]))
    return np.array(vecs) if vecs else np.zeros((0, 4))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video"); p.add_argument("--fps", type=float, default=10)
    p.add_argument("--width", type=int, default=160); p.add_argument("--block", type=int, default=8)
    p.add_argument("--search", type=int, default=6); p.add_argument("-o", "--out", default="flow.json")
    a = p.parse_args()
    frames, (w, h) = read_frames(a.video, a.fps, a.width)
    result = {"source": a.video, "fps": a.fps, "analysis_size": [w, h], "unit": "px (analysis_size基準)/frame", "frames": []}
    prev_mean = 0.0
    for i in range(1, len(frames)):
        v = block_flow(frames[i - 1], frames[i], a.block, a.search)
        mag = np.hypot(v[:, 2], v[:, 3]) if len(v) else np.zeros(0)
        moving = v[mag > 0.5] if len(v) else v
        mean = float(mag.mean()) if len(mag) else 0.0
        rec = {"t": round(i / a.fps, 3), "mean_motion": round(mean, 3),
               "max_motion": round(float(mag.max()) if len(mag) else 0.0, 3),
               "accel": round(mean - prev_mean, 3),
               "dominant_dx": round(float(moving[:, 2].mean()), 3) if len(moving) else 0.0,
               "dominant_dy": round(float(moving[:, 3].mean()), 3) if len(moving) else 0.0,
               "moving_centroid": [round(float(moving[:, 0].mean()), 1), round(float(moving[:, 1].mean()), 1)] if len(moving) else None}
        prev_mean = mean
        result["frames"].append(rec)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"{len(result['frames'])} フレーム間を解析 → {a.out}")


if __name__ == "__main__":
    sys.exit(main())
