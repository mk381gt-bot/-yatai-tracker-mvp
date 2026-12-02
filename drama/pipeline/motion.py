"""静止画 → 縦型モーションクリップ（AI動画化が無いカット用のフォールバック）

プリセット: push_in / pull_out / pan_up / pan_right / static
エフェクト : blast_at（炸裂時刻）に合わせたフラッシュ + 減衰カメラシェイク、
             glow: blue（ホログラム光の脈動）、flicker: redblue / lights
サブピクセル精度のアフィン変換で描画するので zoompan のようなガタつきが出ない。
"""
from __future__ import annotations

import subprocess
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import log


_SOLIDS: dict = {}


def _solid(W: int, H: int, col: tuple) -> Image.Image:
    key = (W, H, col)
    if key not in _SOLIDS:
        _SOLIDS[key] = Image.new("RGB", (W, H), col)
    return _SOLIDS[key]


def _cover(img: Image.Image, W: int, H: int, margin: float) -> Image.Image:
    """9:16 にカバー＆クロップ（ズーム・シェイク用の余白 margin 倍で）"""
    tw, th = int(W * margin), int(H * margin)
    s = max(tw / img.width, th / img.height)
    img = img.resize((max(tw, int(img.width * s + 0.5)), max(th, int(img.height * s + 0.5))), Image.LANCZOS)
    l, t = (img.width - tw) // 2, (img.height - th) // 2
    return img.crop((l, t, l + tw, t + th))


def placeholder(label: str, W: int, H: int, tint=(40, 46, 60)) -> Image.Image:
    """素材が無いカット用のラベル付きプレースホルダー"""
    y = np.linspace(0, 1, H)[:, None, None]
    base = np.array(tint)[None, None, :] * (0.6 + 0.8 * y) + np.array([60, 25, 0]) * (1 - y) ** 3
    img = Image.fromarray(np.clip(np.repeat(base, W, axis=1), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", 56)
    except OSError:
        font = ImageFont.load_default()
    for i, line in enumerate(["PLACEHOLDER", *label.split("\n")]):
        d.text((W // 2, H // 2 - 80 + i * 80), line, fill=(220, 220, 230), font=font, anchor="mm")
    # 画面中央に爆発っぽい光（輝度解析テスト用ではない。フラッシュは motion 側で付ける）
    return img


def render_still(still: Path | None, out: Path, duration: float, motion: dict, W: int, H: int,
                 fps: int, label: str = "") -> None:
    motion = motion or {}
    preset = motion.get("preset", "push_in")
    zoom = float(motion.get("zoom", 1.08))
    shake_amt = float(motion.get("shake", 0.0))
    flash_amt = float(motion.get("flash", 0.0))
    blast_at = motion.get("blast_at")
    glow = motion.get("glow")
    flicker = motion.get("flicker")

    margin = max(zoom, 1.0) * (1.06 if shake_amt else 1.0) + (0.12 if preset.startswith("pan") else 0)
    if still and still.exists():
        src = _cover(Image.open(still).convert("RGB"), W, H, margin)
    else:
        log(f"  素材なし → プレースホルダー: {label.splitlines()[0]}")
        src = _cover(placeholder(label, W, H), W, H, margin)
    sw, sh = src.size
    N = int(round(duration * fps))
    rng = np.random.default_rng(zlib.crc32(label.encode()))

    # シェイク用の滑らかな乱数カーブ
    def smooth_noise(n, k):
        x = rng.standard_normal(n + k)
        return np.convolve(x, np.hanning(k) / np.hanning(k).sum(), "same")[:n]
    sx, sy = smooth_noise(N, 3) * 3.2, smooth_noise(N, 3) * 3.2

    proc = subprocess.Popen(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast",
         "-crf", "12", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)

    for i in range(N):
        t = i / fps
        p = i / max(N - 1, 1)
        e = p * p * (3 - 2 * p)  # ease in-out
        if preset == "pull_out":
            z = zoom - (zoom - 1) * e
        elif preset == "static":
            z = 1.0 + (zoom - 1) * 0.15 * e
        else:
            z = 1.0 + (zoom - 1) * e
        # 出力1pxあたりのソースpx
        scale = (sw / margin) / W / z
        cx, cy = sw / 2, sh / 2
        if preset == "pan_up":
            cy = sh / 2 + (sh - H * scale) / 2 * (0.9 - 1.8 * e) * 0.9
        elif preset == "pan_right":
            cx = sw / 2 + (sw - W * scale) / 2 * (-0.9 + 1.8 * e) * 0.9
        dx = dy = 0.0
        bright = 1.0
        tint = None
        if blast_at is not None:
            dt = t - float(blast_at)
            if dt >= 0 and shake_amt:
                k = shake_amt * 28 * np.exp(-dt / 0.55) + shake_amt * 2.5
                dx, dy = sx[i] * k, sy[i] * k
            if flash_amt:
                if 0 <= dt < 0.6:
                    bright += flash_amt * 1.4 * np.exp(-dt / 0.12)
                    tint = (1.0, 0.82, 0.6)
                elif -0.6 < dt < 0:  # 前兆の青白いチラつき
                    if rng.random() < 0.35:
                        bright += 0.18 * flash_amt
                        tint = (0.8, 0.9, 1.25)
        elif shake_amt:
            dx, dy = sx[i] * shake_amt * 3, sy[i] * shake_amt * 3
        x0 = cx - W * scale / 2 + dx * scale
        y0 = cy - H * scale / 2 + dy * scale
        frame = src.transform((W, H), Image.AFFINE, (scale, 0, x0, 0, scale, y0), resample=Image.BILINEAR)
        if glow == "blue":
            pulse = 0.06 + 0.05 * np.sin(2 * np.pi * 1.3 * t) + (0.08 if rng.random() < 0.04 else 0)
            frame = Image.blend(frame, _solid(W, H, (90, 170, 255)), float(pulse))
        if flicker == "redblue":
            ph = (t * 2.2) % 1.0
            col = (255, 40, 40) if ph < 0.5 else (40, 80, 255)
            frame = Image.blend(frame, _solid(W, H, col), float(0.07 * (0.5 + 0.5 * np.sin(2 * np.pi * 4.4 * t))))
        if flicker == "lights" and rng.random() < 0.18:
            bright *= rng.uniform(0.35, 0.8)
        if bright != 1.0 or tint is not None:
            tr, tg, tb = tint or (1.0, 1.0, 1.0)
            lut = [min(255, int(v * bright * m)) for m in (tr, tg, tb) for v in range(256)]
            frame = frame.point(lut)
        data = frame.tobytes()
        proc.stdin.write(data)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"motion render failed: {out}")


def conform_video(video: Path, out: Path, duration: float, W: int, H: int, fps: int,
                  start: float = 0.0, speed: float = 1.0) -> None:
    """AI動画クリップを規格に揃える（9:16カバー/fps/尺。短ければ最終フレームを延長）
    start: 素材の何秒目から使うか、speed: 再生速度（0.6 = 0.6倍のスロー。フレームブレンドで補間）"""
    pre = f"trim=start={start},setpts=(PTS-STARTPTS)/{speed},"
    rate = f"minterpolate=fps={fps}:mi_mode=blend," if speed != 1.0 else f"fps={fps},"
    vf = (f"{pre}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,{rate}"
          f"tpad=stop_mode=clone:stop_duration={duration},trim=duration={duration},setpts=PTS-STARTPTS")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-map", "0:v:0", "-an",
                    "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
                    str(out)], check=True)
