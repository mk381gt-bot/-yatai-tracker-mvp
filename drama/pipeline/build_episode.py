"""1話（約30秒）を組み立てる

    python -m pipeline.build_episode 3            # 第3話
    python -m pipeline.build_episode 1 2 3        # まとめて
    python -m pipeline.build_episode 3 --no-tts   # TTSを呼ばない（字幕のみ）

処理:
  各カット: AI動画(cut.video)があれば規格化、無ければ静止画からモーション生成（無ければプレースホルダー）
        → 輝度解析で炸裂フレームを検出 → SFXレイヤー描画 → セリフ音声（TTS/収録）を配置
  全体  : カット結合 → セーフゾーン字幕＋話数テロップ焼き込み → 暗転 → ダッキング/リミッター → H.264/AAC
出力: out/epXX/epXX_final.mp4, epXX.srt, epXX.ass, epXX_mix.wav, epXX_report.json
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from . import subtitles
from .common import OUT, decode_audio, has_audio_stream, load_episode, load_series, log, resolve, run, write_wav
from .detect_blast import detect_blast
from .mix import master
from .motion import conform_video, render_still
from .sfx import render_layers
from .tts import line_audio

TAIL = 0.5
# ffmpeg標準AACは既定設定(twoloop+TNS+PNS)だと過渡部で1サンプルのスパイクや大きなオーバーシュートを出す。
# fast + TNS/PNS無効が最もピークが素直（実測: 既定 +3.6dB → +0.7dB）
AAC_OPTS = ["-aac_coder", "fast", "-aac_tns", "0", "-aac_pns", "0"]


def measure_loudness(path) -> dict:
    """ffmpeg ebur128 で統合ラウドネスとトゥルーピークを実測"""
    import re
    import subprocess
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0",
                        "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    p = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    return {"integrated": float(i.group(1)) if i else None, "true_peak": float(p.group(1)) if p else -99.0}  # カット境界をまたいで残響を残す秒数


def export_clean(clips, out, total, end_fade, V, fps) -> None:
    """テロップ・字幕なし／音声トラックなしの映像のみ（外部で音付けする用）。暗転は残す"""
    inputs = sum((["-i", str(c)] for c in clips), [])
    vchain = "".join(f"[{i}:v]" for i in range(len(clips)))
    fc = (f"{vchain}concat=n={len(clips)}:v=1:a=0,"
          f"fade=t=out:st={total - end_fade:.3f}:d={end_fade:.3f},format=yuv420p[v]")
    run(["ffmpeg", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-an",
         "-c:v", "libx264", "-preset", V.get("preset", "medium"), "-crf", str(V.get("crf", 18)),
         "-r", str(fps), "-profile:v", "high", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out)])


def build(ep_ref, use_tts: bool = True, clean: bool = False) -> dict:
    series = load_series()
    ep = load_episode(ep_ref)
    V, A = series["video"], series["audio"]
    W, H, fps, sr = V["width"], V["height"], V["fps"], A["sample_rate"]
    eid = ep["id"]
    work = OUT / eid / "work"
    work.mkdir(parents=True, exist_ok=True)
    total = sum(float(c["duration"]) for c in ep["cuts"])
    N = int(round(total * sr))
    sfx_bus = np.zeros((N + int(TAIL * sr), 2))
    dlg_bus = np.zeros_like(sfx_bus)
    events, report, clips = [], {"episode": eid, "cuts": []}, []

    t0 = 0.0
    for ci, cut in enumerate(ep["cuts"]):
        dur = float(cut["duration"])
        clip = work / f"{cut['id']}.mp4"
        src_video = resolve(cut.get("video"))
        src_still = resolve(cut.get("still"))
        if src_video and src_video.exists():
            log(f"{eid}/{cut['id']}: AI動画を規格化 {src_video.name}")
            conform_video(src_video, clip, dur, W, H, fps,
                          float(cut.get("in", 0.0)), float(cut.get("speed", 1.0)))
            source = str(src_video.name)
        else:
            log(f"{eid}/{cut['id']}: 静止画からモーション生成 ({(cut.get('motion') or {}).get('preset', 'push_in')})")
            render_still(src_still, clip, dur, cut.get("motion"), W, H, fps,
                         label=f"{eid} {cut['id']}\n{ep.get('title', '')}")
            source = str(src_still.name) if src_still and src_still.exists() else "placeholder"
        clips.append(clip)

        # 炸裂フレーム検出（at: auto の層がある時だけ）
        blast_t, det = None, None
        if any(L.get("at") == "auto" for L in cut.get("sfx") or []):
            hint = (cut.get("motion") or {}).get("blast_at")
            det = detect_blast(clip, fallback=hint)
            blast_t = det["time"]
            log(f"  炸裂フレーム: {blast_t:.2f}s (frame {det['frame']}, confidence {det['confidence']})")

        # SFX（境界をまたいでTAIL秒伸ばし、フェードで次カットへ渡す）
        if clean:  # 音を作らず、タイミング情報だけ記録
            for line in cut.get("lines") or []:
                st = t0 + float(line.get("at", 0))
                events.append({"start": st, "end": st + max(1.2, len(line["text"]) * 0.16),
                               "text": line["text"], "speaker": line["speaker"]})
            report["cuts"].append({"id": cut["id"], "start": t0, "duration": dur, "source": source, "blast": det,
                                   "blast_time_in_episode": (t0 + det["time"]) if det else None,
                                   "lines": [e for e in events if t0 <= e["start"] < t0 + dur]})
            t0 += dur
            continue
        cut_sfx = render_layers(cut.get("sfx"), dur + TAIL, blast_t, seed=int(ep["number"]) * 10 + ci)
        fo = np.ones(len(cut_sfx))
        a, b = int((dur - 0.1) * sr), len(cut_sfx)
        fo[a:b] = np.linspace(1, 0, b - a) ** 2
        cut_sfx *= fo[:, None]
        i0 = int(round(t0 * sr))
        sfx_bus[i0:i0 + len(cut_sfx)] += cut_sfx[: len(sfx_bus) - i0]

        # AI動画自体の音を活かす場合
        if src_video and src_video.exists() and cut.get("keep_video_audio") and has_audio_stream(src_video):
            va = decode_audio(src_video, sr)[: int(dur * sr)] * float(cut.get("video_audio_gain", 0.6))
            sfx_bus[i0:i0 + len(va)] += va

        # セリフ
        for line in cut.get("lines") or []:
            st = t0 + float(line.get("at", 0))
            audio = line_audio(line, series, sr, use_tts)
            if audio is not None:
                j = int(round(st * sr))
                m = min(len(audio), len(dlg_bus) - j)
                dlg_bus[j:j + m] += audio[:m]
                length = len(audio) / sr
            else:
                length = max(1.2, len(line["text"]) * 0.16)
            end = st + float(line.get("duration", length + 0.45))
            end = min(end, t0 + dur + (0 if ci == len(ep["cuts"]) - 1 else 0.4))
            events.append({"start": st, "end": end, "text": line["text"], "speaker": line["speaker"]})

        report["cuts"].append({"id": cut["id"], "start": t0, "duration": dur, "source": source,
                               "blast": det, "lines": [e for e in events if t0 <= e["start"] < t0 + dur]})
        t0 += dur

    end_fade = float(ep.get("end_fade", 0.8))
    if clean:
        out = OUT / eid / f"{eid}_clean.mp4"
        export_clean(clips, out, total, end_fade, V, fps)
        report.update({"clean": str(out.relative_to(OUT.parent)), "duration": total})
        (OUT / eid / f"{eid}_clean_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                                           encoding="utf-8")
        log(f"完成（テロップ無し・無音）: {out}")
        return report

    # 字幕
    telop_span = tuple(ep.get("telop_span", (0.2, 4.0)))
    ass = subtitles.write(OUT / eid / f"{eid}.ass",
                          subtitles.build_ass(events, series, W, H, ep.get("telop"), telop_span))
    subtitles.write(OUT / eid / f"{eid}.srt", subtitles.build_srt(events))

    # 音声マスタリング
    mix = master(sfx_bus[:N], dlg_bus[:N], A, end_fade)
    wav = OUT / eid / f"{eid}_mix.wav"
    write_wav(wav, mix, sr)

    # 映像結合 + 字幕焼き込み + 暗転 + 音声mux
    final = OUT / eid / f"{eid}_final.mp4"
    inputs = sum((["-i", str(c)] for c in clips), [])
    vchain = "".join(f"[{i}:v]" for i in range(len(clips)))
    ass_path = str(ass).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    fc = (f"{vchain}concat=n={len(clips)}:v=1:a=0,ass='{ass_path}',"
          f"fade=t=out:st={total - end_fade:.3f}:d={end_fade:.3f},format=yuv420p[v]")
    run(["ffmpeg", "-y", *inputs, "-i", str(wav), "-filter_complex", fc, "-map", "[v]", "-map", f"{len(clips)}:a",
         "-c:v", "libx264", "-preset", V.get("preset", "medium"), "-crf", str(V.get("crf", 18)),
         "-r", str(fps), "-profile:v", "high", "-c:a", "aac", *AAC_OPTS, "-b:a", A.get("bitrate", "192k"),
         "-ar", str(sr), "-ac", "2", "-t", f"{total:.3f}", "-movflags", "+faststart", str(final)])
    # AAC化後のトゥルーピークを実測し、上限超えなら音量を下げて音声だけ再mux（映像は再エンコードしない）
    limit = float(A.get("final_true_peak_db", -0.5))
    loud = measure_loudness(final)
    gain = 0.0
    for _ in range(3):
        if loud["true_peak"] <= limit:
            break
        gain += limit - loud["true_peak"] - 0.2
        log(f"  AAC後トゥルーピーク {loud['true_peak']} dBTP → 合計 {gain:.1f} dB 下げて音声のみ再mux")
        write_wav(wav, mix * 10 ** (gain / 20), sr)
        tmp = final.with_suffix(".tmp.mp4")
        run(["ffmpeg", "-y", "-i", str(final), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
             "-c:a", "aac", *AAC_OPTS, "-b:a", A.get("bitrate", "192k"), "-ar", str(sr), "-ac", "2",
             "-t", f"{total:.3f}", "-movflags", "+faststart", str(tmp)])
        tmp.replace(final)
        loud = measure_loudness(final)
    report.update({"final": str(final.relative_to(OUT.parent)), "duration": total,
                   "loudness_lufs": loud["integrated"], "true_peak_dbtp": loud["true_peak"]})
    (OUT / eid / f"{eid}_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"完成: {final}  ({loud['integrated']} LUFS / true peak {loud['true_peak']} dBTP)")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episodes", nargs="+", help="話数 (例: 3) または yaml パス")
    ap.add_argument("--no-tts", action="store_true", help="TTSを呼ばない（収録音声 or 字幕のみ）")
    ap.add_argument("--clean", action="store_true", help="テロップ・字幕なし／無音の映像だけ書き出す（外部で音付け用）")
    a = ap.parse_args()
    for e in a.episodes:
        build(e, use_tts=not a.no_tts, clean=a.clean)


if __name__ == "__main__":
    main()
