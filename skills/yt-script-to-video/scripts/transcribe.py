"""ナレーション音声を文字起こしし、文ごとの開始時刻を出す。
使い方: python3 transcribe.py narration.mp3 [--words]
- faster-whisper が無ければ: pip install faster-whisper
- 音声は ffmpeg で 16kHz モノラルに変換してから渡す（av の版違いで直接読むと失敗することがあるため）
- 出力: 区間ごとの「開始 終了 テキスト」と、無音区間（silencedetect）の一覧。
  whisper の単語時刻は「間」の直前に寄りがちなので、文の開始は無音区間の終わり(silence_end)で合わせるのが正確。
"""
import sys, subprocess, re, tempfile, os
import numpy as np
src=sys.argv[1]; words="--words" in sys.argv
tmp=tempfile.mktemp(suffix=".f32")
subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-ar","16000","-ac","1","-f","f32le",tmp],check=True)
a=np.fromfile(tmp,dtype=np.float32); os.remove(tmp)
dur=len(a)/16000
from faster_whisper import WhisperModel
m=WhisperModel("small",device="cpu",compute_type="int8")
segs,_=m.transcribe(a,language="ja",word_timestamps=words)
print(f"# duration {dur:.2f}s")
print("# --- segments ---")
for s in segs:
    print(f"{s.start:7.2f} {s.end:7.2f} {s.text}")
    if words:
        for w in s.words: print(f"        {w.start:7.2f} {w.word}")
print("# --- silences (start -> end) ---")
r=subprocess.run(["ffmpeg","-i",src,"-af","silencedetect=noise=-35dB:d=0.3","-f","null","-"],capture_output=True,text=True)
st=None
for k,v in re.findall(r"silence_(start|end): ([0-9.]+)",r.stderr):
    if k=="start": st=float(v)
    else: print(f"{(st or 0):7.2f} -> {float(v):7.2f}")
