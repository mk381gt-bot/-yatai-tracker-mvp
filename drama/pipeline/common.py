"""共通ユーティリティ：設定読込・パス解決・ffmpeg実行・音声I/O"""
from __future__ import annotations

import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent  # drama/
OUT = ROOT / "out"
CACHE = ROOT / "cache"


def log(msg: str) -> None:
    print(f"[drama] {msg}", file=sys.stderr, flush=True)


def load_series() -> dict:
    with open(ROOT / "series.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_episode(ep: str | int) -> dict:
    """ep: 3 / "ep03" / "episodes/ep03.yaml" のいずれでも可"""
    p = Path(str(ep))
    if not p.suffix:
        n = int(str(ep).lower().replace("ep", ""))
        p = ROOT / "episodes" / f"ep{n:02d}.yaml"
    elif not p.is_absolute():
        p = (Path.cwd() / p) if (Path.cwd() / p).exists() else ROOT / p
    with open(p, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    data.setdefault("id", f"ep{int(data['number']):02d}")
    return data


def resolve(path: str | None) -> Path | None:
    if not path:
        return None
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def run(cmd: list[str], quiet: bool = True) -> None:
    if quiet:
        cmd = [cmd[0], "-hide_banner", "-loglevel", "error", *cmd[1:]] if cmd[0] in ("ffmpeg", "ffprobe") else cmd
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(map(str, cmd))}\n{r.stderr[-3000:]}")


def probe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def has_audio_stream(path: Path) -> bool:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    return bool(r.stdout.strip())


def decode_audio(path: Path, sr: int = 48000) -> np.ndarray:
    """任意の音声/動画ファイル → float32 (N, 2)"""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).copy()


def write_wav(path: Path, audio: np.ndarray, sr: int = 48000) -> None:
    """float (N,2) → 24bit PCM WAV"""
    path.parent.mkdir(parents=True, exist_ok=True)
    a = np.clip(audio, -1.0, 1.0)
    i32 = (a * (2**23 - 1)).astype(np.int32)
    b = i32.astype("<i4").tobytes()
    # 24bit: 各4byteサンプルの下位3byteを取り出す
    raw = np.frombuffer(b, dtype=np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(sr)
        w.writeframes(raw)
