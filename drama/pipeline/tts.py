"""キャラクター別セリフ音声

優先順位:
  1. line.audio にファイル指定があればそれ（収録音声の差し替え）
  2. ElevenLabs TTS（series.yaml の characters.<id>.voice_id）。cache/tts にキャッシュ
  ※ TTSは必ず eleven_v4。設定が違う・生成に失敗した場合は字幕だけで続行せずエラーで止める
     （音声なしで組みたい時だけ --no-tts を明示）

CLI（単体テスト用）:
    python -m pipeline.tts hero "どうなってる？ 何があった？" -o out/test.mp3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from .common import CACHE, decode_audio, load_series, log, resolve
from .sfx import fft_filter

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format={fmt}"
REQUIRED_MODEL = "eleven_v4"  # 運用ルール：セリフ音声は必ず ElevenLabs v4


def elevenlabs_tts(text: str, voice_id: str, model_id: str, voice_settings: dict, fmt: str) -> Path:
    key = hashlib.sha1(json.dumps([text, voice_id, model_id, voice_settings, fmt], ensure_ascii=False,
                                  sort_keys=True).encode()).hexdigest()[:16]
    out = CACHE / "tts" / f"{voice_id}_{key}.mp3"
    if out.exists() and out.stat().st_size > 0:
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps({"text": text, "model_id": model_id, "voice_settings": voice_settings}).encode()
    req = urllib.request.Request(
        API.format(voice=voice_id, fmt=fmt), data=body, method="POST",
        headers={"Content-Type": "application/json", "Accept": "audio/mpeg",
                 # 実キーは環境変数、無ければダミー（プロキシが認証を注入する環境用）
                 "xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")})
    with urllib.request.urlopen(req, timeout=60) as r:
        out.write_bytes(r.read())
    return out


def radio_fx(x: np.ndarray) -> np.ndarray:
    """通信機越しの声（帯域制限 + 軽い歪み）"""
    y = fft_filter(x, lo=380, hi=3400, order=3)
    y = np.tanh(y * 2.2) / 2.2
    return y * 1.3


def line_audio(line: dict, series: dict, sr: int = 48000, use_tts: bool = True) -> np.ndarray | None:
    """セリフ1行の音声 (N,2) を返す。音量は -1dBFS 付近のピークに正規化"""
    src = resolve(line.get("audio"))
    audio = None
    if src and src.exists():
        audio = decode_audio(src, sr)
    elif use_tts:
        ch = series["characters"].get(line["speaker"], {})
        voice = ch.get("voice_id")
        if voice:
            cfg = series.get("tts", {})
            model = cfg.get("model_id")
            if model != REQUIRED_MODEL:
                raise SystemExit(f"TTSモデルは {REQUIRED_MODEL} 固定です（series.yaml の tts.model_id = {model}）")
            try:
                mp3 = elevenlabs_tts(line.get("tts_text", line["text"]), voice, model,
                                     ch.get("voice_settings", {}), cfg.get("output_format", "mp3_44100_128"))
            except urllib.error.HTTPError as e:
                raise SystemExit(f"v4でのTTS生成に失敗: {line['text']} / {e.code} {e.read()[:300]!r}")
            except (urllib.error.URLError, OSError) as e:
                raise SystemExit(f"v4でのTTS生成に失敗: {line['text']} / {e}")
            log(f"  セリフ音声 ({model}): {line['speaker']}「{line['text']}」")
            audio = decode_audio(mp3, sr)
    if audio is None or len(audio) == 0:
        return None
    # 先頭・末尾の無音を詰める
    env = np.abs(audio).max(axis=1)
    idx = np.where(env > 0.01)[0]
    if len(idx):
        audio = audio[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.08 * sr)]
    if line.get("fx") == "radio":
        audio = radio_fx(audio)
    peak = np.abs(audio).max()
    return audio * (0.85 / peak) * float(line.get("gain", 1.0)) if peak > 0 else audio


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("speaker")
    ap.add_argument("text")
    ap.add_argument("-o", "--out", type=Path, default=Path("tts_test.wav"))
    a = ap.parse_args()
    from .common import write_wav
    audio = line_audio({"speaker": a.speaker, "text": a.text}, load_series())
    if audio is None:
        raise SystemExit("TTS失敗")
    write_wav(a.out, audio)
    print(a.out)


if __name__ == "__main__":
    main()
