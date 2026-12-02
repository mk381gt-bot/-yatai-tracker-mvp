"""効果音の候補を「番号読み上げ付き」の試聴ファイル1本にまとめる（ユーザーに選んでもらう用）

    python -m pipeline.audition episodes/ep02_audition.yaml

audition.yaml の形式:
    episode: 2
    length: 3          # 各候補の秒数
    influence: 0.75
    slots:
      A: ["car crash, two cars collide ...", "...", "..."]
      B: [...]
出力: out/epXX/<名前>.m4a と、番号→指示文の対応 <名前>.json
番号は eleven_v4 で「Aの1」と読み上げる。選ばれた候補は overlay.yaml に
同じ prompt / length / influence で書けば、キャッシュから全く同じ音が使われる。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from .common import OUT, decode_audio, load_series, run, write_wav
from .el_sfx import generate
from .mix import peak_limiter
from .tts import REQUIRED_MODEL, elevenlabs_tts

SR = 48000


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", type=Path)
    ap.add_argument("--voice", default="hero", help="番号を読み上げるキャラID（series.yaml）")
    a = ap.parse_args()
    cfg = yaml.safe_load(a.config.read_text(encoding="utf-8"))
    series = load_series()
    ch = series["characters"][a.voice]
    length, infl = float(cfg.get("length", 3)), float(cfg.get("influence", 0.75))

    def say(t: str) -> np.ndarray:
        mp3 = elevenlabs_tts(t, ch["voice_id"], REQUIRED_MODEL, ch.get("voice_settings", {}), "mp3_44100_128")
        return decode_audio(mp3, SR) * 0.6

    sil = lambda d: np.zeros((int(d * SR), 2))
    parts, index = [], {}
    for slot, prompts in cfg["slots"].items():
        for i, p in enumerate(prompts, 1):
            x = decode_audio(generate(p, length, infl), SR)
            x = x / (np.abs(x).max() + 1e-9) * 0.8
            parts += [say(f"{slot}の{i}"), sil(0.4), x, sil(0.9)]
            index[f"{slot}{i}"] = {"prompt": p, "length": length, "influence": infl}
    eid = f"ep{int(cfg['episode']):02d}"
    out = OUT / eid
    out.mkdir(parents=True, exist_ok=True)
    wav = out / f"{a.config.stem}.wav"
    write_wav(wav, peak_limiter(np.concatenate(parts), -1.5))
    m4a = wav.with_suffix(".m4a")
    run(["ffmpeg", "-y", "-i", str(wav), "-c:a", "aac", "-aac_coder", "fast", "-aac_tns", "0", "-aac_pns", "0",
         "-b:a", "192k", str(m4a)])
    wav.unlink()
    m4a.with_suffix(".json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(m4a)


if __name__ == "__main__":
    main()
