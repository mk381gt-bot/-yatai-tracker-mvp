"""ユーザーが音付けした動画/音声に、爆発音などのSFXを重ねて厚みを出す

    python -m pipeline.layer_sfx 1 path/to/user_mix.mov

設定: episodes/epXX_overlay.yaml（時刻はエピソード全体の秒）
出力: out/epXX/
  epXX_overlay_mix.wav   … ユーザー音声＋追加SFXの完成音声（高画質の元動画に差し替える用）
  epXX_sfx_only.wav      … 追加SFXだけ（自分でバランスを取りたい時用）
  epXX_overlay_preview.mp4 … 入力動画の映像（コピー）＋完成音声
"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import yaml

from .build_episode import AAC_OPTS, measure_loudness
from .common import OUT, ROOT, decode_audio, has_audio_stream, log, probe_duration, run, write_wav
from .mix import peak_limiter
from .el_sfx import generate as el_generate
from .sfx import fft_filter, render_layers

SR = 48000


def render_el(L: dict) -> np.ndarray:
    """type: el（ElevenLabs生成音）を読み込み、フィルタ・速度・フェードを掛ける"""
    x = decode_audio(el_generate(L["prompt"], L.get("length", 4), L.get("influence", 0.5), int(L.get("variant", 0))), SR)
    if L.get("trim"):
        x = x[: int(float(L["trim"]) * SR)]
    if L.get("slow"):  # ピッチごと引き伸ばすスロー（スローモーション用）
        f = float(L["slow"])
        idx = np.arange(0, len(x) - 1, f)
        i0 = idx.astype(int)
        fr = (idx - i0)[:, None]
        x = x[i0] * (1 - fr) + x[i0 + 1] * fr
    if L.get("lowpass"):
        x = fft_filter(x, hi=float(L["lowpass"]))
    if L.get("highpass"):
        x = fft_filter(x, lo=float(L["highpass"]))
    n = len(x)
    env = np.ones(n)
    fi, fo = int(float(L.get("fade_in", 0.02)) * SR), int(float(L.get("fade_out", 0.3)) * SR)
    if fi:
        env[:min(fi, n)] = np.linspace(0, 1, min(fi, n))
    if fo:
        env[n - min(fo, n):] *= np.linspace(1, 0, min(fo, n))
    if L.get("pan") is not None:
        p = float(L["pan"])
        x = x * np.array([1 - max(0, p), 1 + min(0, p)])
    return x * env[:, None] * float(L.get("gain", 1.0))


def render_overlay(layers: list[dict], total: float) -> np.ndarray:
    bus = np.zeros((int(total * SR), 2))
    for i, L in enumerate(layers):
        L = dict(L)
        if L["type"] == "el":
            seg = render_el(L)
            j = int(float(L["at"]) * SR)
            if j < len(bus):
                bus[j:j + len(seg)] += seg[: len(bus) - j]
            continue
        at = L.get("at")
        start = float(L.pop("start", (at - 0.05) if at is not None else 0.0))
        end = float(L.pop("end", min(total, (at or 0) + 5.0)))
        start = max(0.0, start)
        end = min(total, end)
        tail_fade = L.get("fade") == "out_tail"
        if tail_fade:
            L.pop("fade")
        if at is not None:
            L["at"] = float(at) - start
        seg = render_layers([L], end - start, None, seed=100 + i)
        n = len(seg)
        k = min(n // 2, int(0.03 * SR))
        env = np.ones(n)
        env[:k] = np.linspace(0, 1, k)
        env[n - k:] = np.linspace(1, 0, k)
        if tail_fade:
            m = min(n, int(0.6 * SR))
            env[n - m:] *= np.linspace(1, 0, m) ** 2
        seg *= env[:, None]
        j = int(start * SR)
        bus[j:j + n] += seg[: len(bus) - j]
    return bus


def master_to(x: np.ndarray, target_lufs: float, tp_db: float) -> np.ndarray:
    """実測ラウドネスに合わせてゲイン → トゥルーピークリミッター を数回反復"""
    g = 0.0
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "m.wav"
        y = x
        for _ in range(4):
            y = peak_limiter(peak_limiter(x * 10 ** (g / 20), tp_db - 0.5), tp_db - 0.5)
            write_wav(tmp, y)
            lu = measure_loudness(tmp)["integrated"]
            if lu is None or abs(lu - target_lufs) < 0.3:
                break
            g += target_lufs - lu
    return y


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode", type=int)
    ap.add_argument("media", type=Path, help="音付け済みの動画 or 音声")
    ap.add_argument("--sfx-gain-db", type=float, help="追加SFXの音量（overlay.yaml より優先）")
    a = ap.parse_args()
    eid = f"ep{a.episode:02d}"
    cfg = yaml.safe_load((ROOT / "episodes" / f"{eid}_overlay.yaml").read_text(encoding="utf-8"))
    out = OUT / eid
    out.mkdir(parents=True, exist_ok=True)

    total = probe_duration(a.media)
    user = decode_audio(a.media, SR) if has_audio_stream(a.media) else np.zeros((int(total * SR), 2))
    n = len(user)
    sfx = render_overlay(cfg["layers"], n / SR)[:n]
    g = a.sfx_gain_db if a.sfx_gain_db is not None else float(cfg.get("sfx_gain_db", 0))
    sfx *= 10 ** (g / 20)
    # 追加SFXは元の音と比べて聴こえる大きさに揃える（元の平均RMS基準）
    ref = np.sqrt((user ** 2).mean())
    if ref > 1e-4:  # ユーザー音声がある時だけ、それに比率を合わせる
        sfx *= min(4.0, ref / (np.sqrt((sfx ** 2).mean()) + 1e-9) * 1.1)

    tp = float(cfg.get("true_peak_db", -1.0))
    write_wav(out / f"{eid}_sfx_only.wav", peak_limiter(sfx, tp - 0.5))
    mix = master_to(user + sfx, float(cfg.get("target_lufs", -14)), tp)
    wav = out / f"{eid}_overlay_mix.wav"
    write_wav(wav, mix)

    preview = out / f"{eid}_overlay_preview.mp4"
    vcodec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                             "stream=codec_name", "-of", "csv=p=0", str(a.media)],
                            capture_output=True, text=True).stdout.strip()
    if vcodec:
        tag = ["-tag:v", "hvc1"] if vcodec == "hevc" else []
        run(["ffmpeg", "-y", "-i", str(a.media), "-i", str(wav), "-map", "0:v:0", "-map", "1:a", "-c:v", "copy",
             *tag, "-c:a", "aac", *AAC_OPTS, "-b:a", "192k", "-ar", str(SR), "-shortest",
             "-movflags", "+faststart", str(preview)])
        lo = measure_loudness(preview)
        log(f"プレビュー: {preview}  ({lo['integrated']} LUFS / true peak {lo['true_peak']} dBTP)")
    log(f"完成音声: {wav}")


if __name__ == "__main__":
    main()
