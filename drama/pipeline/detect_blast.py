"""輝度解析による爆発（炸裂）フレーム検出

動画を小さいグレースケールに落として各フレームの平均輝度を取り、
「直前フレームからの輝度上昇量」が最大になるフレームを炸裂点とみなす。
画面全体の平均だけだと小さな爆発を取りこぼすので、上位10%の明るい画素の平均も併用する。

CLI:
    python -m pipeline.detect_blast input.mp4 [--plot luma.csv]
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

AW, AH = 72, 128  # 解析解像度（9:16）


def luma_curve(video: Path) -> tuple[np.ndarray, np.ndarray, float]:
    """(全体平均輝度, 明部平均輝度, fps) を返す"""
    fps_out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate",
         "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True).stdout.strip()
    num, _, den = fps_out.partition("/")
    fps = float(num) / float(den or 1)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:v:0", "-vf", f"scale={AW}:{AH},format=gray",
         "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, AH * AW).astype(np.float32) / 255.0
    mean = frames.mean(axis=1)
    k = max(1, int(frames.shape[1] * 0.10))
    hi = np.sort(frames, axis=1)[:, -k:].mean(axis=1)
    return mean, hi, fps


def detect_blast(video: Path, min_time: float = 0.3, fallback: float | None = None) -> dict:
    """炸裂時刻（秒）と信頼度を返す。

    score = Δ平均輝度 + 0.5 * Δ明部輝度（2フレーム幅の上昇も見る）
    """
    mean, hi, fps = luma_curve(video)
    if len(mean) < 3:
        return {"time": fallback or 0.0, "frame": 0, "fps": fps, "confidence": 0.0}
    sig = mean + 0.5 * hi
    d1 = np.diff(sig, prepend=sig[0])
    d2 = sig - np.concatenate([[sig[0]] * 2, sig[:-2]])
    score = np.maximum(d1, 0.6 * d2)
    start = int(min_time * fps)
    score[:start] = -1
    f = int(np.argmax(score))
    # 2フレーム幅で上昇していた場合は、上昇が始まったフレームに寄せる
    if f > 0 and d1[f] < 0.5 * score[f] and d1[f - 1] > 0:
        f -= 1
    noise = float(np.median(np.abs(d1[start:]))) + 1e-4
    confidence = float(min(1.0, score[f] / (noise * 12)))
    t = f / fps
    if confidence < 0.25 and fallback is not None:
        t = fallback
    return {"time": round(t, 3), "frame": f, "fps": fps, "confidence": round(confidence, 3),
            "jump": round(float(score[f]), 4)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--min-time", type=float, default=0.3)
    ap.add_argument("--csv", type=Path, help="フレームごとの輝度カーブをCSV出力")
    a = ap.parse_args()
    res = detect_blast(a.video, a.min_time)
    print(json.dumps(res, ensure_ascii=False))
    if a.csv:
        mean, hi, fps = luma_curve(a.video)
        with open(a.csv, "w") as f:
            f.write("frame,time,mean,highlight\n")
            for i, (m, h) in enumerate(zip(mean, hi)):
                f.write(f"{i},{i / fps:.3f},{m:.4f},{h:.4f}\n")


if __name__ == "__main__":
    main()
