"""汎用：任意の爆発動画に「輝度解析ベースの自動爆破SFX」を付ける

第2話カット1テスト（ep2_cut1_sfx.mp4）と同じ処理を、どの動画にも1コマンドで適用する。

    python -m pipeline.auto_sfx in.mp4 -o out.mp4 [--space underpass] [--at 1.88] [--keep-audio 0.5]

  --space : street（ビル街）/ underpass（高架下）/ elevated（高架）
  --at    : 炸裂時刻を手動指定（省略時は輝度解析で自動検出）
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .common import decode_audio, has_audio_stream, load_series, log, probe_duration, run, write_wav
from .build_episode import AAC_OPTS
from .detect_blast import detect_blast
from .mix import master
from .sfx import render_layers


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--space", default="street", choices=["street", "underpass", "elevated"])
    ap.add_argument("--at", type=float, help="炸裂時刻（秒）。省略で自動検出")
    ap.add_argument("--size", type=float, default=1.0, help="爆発の規模（0.6〜1.5）")
    ap.add_argument("--keep-audio", type=float, default=0.0, help="元動画の音を残す音量（0で無音化）")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    cfg = load_series()["audio"]
    sr = cfg["sample_rate"]
    dur = probe_duration(a.video)
    if a.at is None:
        det = detect_blast(a.video)
        at = det["time"]
        log(f"炸裂フレーム検出: {at:.3f}s  frame={det['frame']}  confidence={det['confidence']}")
    else:
        at = a.at
    sfx = render_layers([{"type": "blast", "at": at, "space": a.space, "size": a.size}], dur, None, a.seed)
    if a.keep_audio > 0 and has_audio_stream(a.video):
        orig = decode_audio(a.video, sr)[: len(sfx)]
        sfx[: len(orig)] += orig * a.keep_audio
    mix = master(sfx, np.zeros_like(sfx), cfg, end_fade=0.3)
    out = a.out or a.video.with_name(a.video.stem + "_sfx.mp4")
    wav = out.with_suffix(".wav")
    write_wav(wav, mix, sr)
    run(["ffmpeg", "-y", "-i", str(a.video), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", *AAC_OPTS, "-b:a", cfg.get("bitrate", "192k"), "-ar", str(sr), "-shortest",
         "-movflags", "+faststart", str(out)])
    wav.unlink()
    log(f"完成: {out}")


if __name__ == "__main__":
    main()
