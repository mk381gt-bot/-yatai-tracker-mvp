#!/usr/bin/env bash
# 音声ファイルの実際の長さから、場面の長さ（フレーム数）をJSONで出す（元ID: VT026）
# 使い方: scripts/audio_durations.sh <音声フォルダ> [fps=30] [台詞後の間(秒)=0.1]
# 末尾の無音を検出して差し引いてから間を足すので、無音と間の二重加算を避けられる。
set -euo pipefail
dir="${1:?音声フォルダ}"; fps="${2:-30}"; gap="${3:-0.1}"
echo "["; first=1
for f in "$dir"/*.{wav,mp3,m4a,aac,ogg}; do
  [ -e "$f" ] || continue
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  # 末尾無音の開始位置（-40dB, 0.05秒以上）。無ければ全長を発話長とする
  ss=$(ffmpeg -hide_banner -i "$f" -af silencedetect=n=-40dB:d=0.05 -f null - 2>&1 | grep -o 'silence_start: [0-9.]*' | tail -1 | awk '{print $2}' || true)
  se=$(ffmpeg -hide_banner -i "$f" -af silencedetect=n=-40dB:d=0.05 -f null - 2>&1 | grep -o 'silence_end: [0-9.]*' | tail -1 | awk '{print $2}' || true)
  speech=$(awk -v d="$d" -v ss="${ss:-}" -v se="${se:-}" 'BEGIN{ if(ss!="" && (se=="" || se+0>=d-0.02) && ss+0>0) print ss; else print d }')
  frames=$(awk -v s="$speech" -v g="$gap" -v fps="$fps" 'BEGIN{x=(s+g)*fps; printf "%d", (x==int(x))?x:int(x)+1}')
  [ $first -eq 1 ] || echo ","; first=0
  printf '  {"file": "%s", "file_sec": %.3f, "speech_sec": %.3f, "gap_sec": %s, "frames": %d}' "$(basename "$f")" "$d" "$speech" "$gap" "$frames"
done
echo; echo "]"
