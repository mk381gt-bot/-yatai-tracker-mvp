"""ElevenLabs Sound Effects（文章 → 効果音）。悲鳴・足音・群衆など合成で作りにくい音用

    python -m pipeline.el_sfx "crowd screaming and running" 5 -o test.mp3
生成結果は cache/sfx にキャッシュ（同じ文章・長さなら再生成しない）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.request
from pathlib import Path

from .common import CACHE

API = "https://api.elevenlabs.io/v1/sound-generation"


def generate(text: str, duration: float, influence: float = 0.5, variant: int = 0) -> Path:
    duration = max(0.5, min(22.0, float(duration)))
    key = hashlib.sha1(json.dumps([text, duration, influence] + ([variant] if variant else [])).encode()).hexdigest()[:16]
    out = CACHE / "sfx" / f"{key}.mp3"
    if out.exists() and out.stat().st_size > 0:
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps({"text": text, "duration_seconds": duration, "prompt_influence": influence}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Content-Type": "application/json", "Accept": "audio/mpeg",
        "xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")})
    with urllib.request.urlopen(req, timeout=120) as r:
        out.write_bytes(r.read())
    (out.with_suffix(".txt")).write_text(f"{text}\n{duration}s influence={influence}\n", encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("duration", type=float)
    ap.add_argument("-o", "--out", type=Path)
    a = ap.parse_args()
    p = generate(a.text, a.duration)
    if a.out:
        a.out.write_bytes(p.read_bytes())
    print(a.out or p)


if __name__ == "__main__":
    main()
