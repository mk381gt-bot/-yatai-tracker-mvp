"""音声・動画を faster-whisper で文字起こしする。
使い方:
  python whisper_words.py FILE                     # 全体をセグメント単位で（読み間違いチェック用）
  python whisper_words.py FILE --windows 120-130 140-158
                                                   # 指定区間を単語単位の時刻で（チャプター・ショートの切り位置用）
faster-whisper の av 依存で落ちる環境があるため、ffmpeg で 16kHz mono に変換して渡す。"""
import subprocess, sys, numpy as np
from faster_whisper import WhisperModel
f = sys.argv[1]
m = WhisperModel("small", device="cpu", compute_type="int8")
def load(a=None, d=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(a), "-t", str(d)] if a is not None else []) + \
          ["-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)
if "--windows" in sys.argv:
    for w in sys.argv[sys.argv.index("--windows") + 1:]:
        a, b = map(float, w.split("-"))
        segs, _ = m.transcribe(load(a, b - a), language="ja", word_timestamps=True)
        print(w, " ".join(f"{a + x.start:.1f}{x.word}" for s in segs for x in s.words), flush=True)
else:
    segs, _ = m.transcribe(load(), language="ja", vad_filter=True)
    for s in segs: print(f"{s.start:7.2f} {s.end:7.2f} {s.text}", flush=True)
