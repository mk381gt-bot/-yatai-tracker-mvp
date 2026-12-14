#!/usr/bin/env bash
# 2つのクリップをトランジションでつなぐ（元ID: VT037）
# 使い方: scripts/transition.sh <A.mp4> <B.mp4> <出力> [種類=crossfade|dissolve|fadeblack|wipeleft ...] [秒=0.5]
#   クロスフェード→fade / クロスディゾルブ→dissolve / 暗転→fadeblack （ffmpeg xfade のtransition名）
# 音声は両方にある場合だけ acrossfade でつなぐ。2本は同じ解像度・fps であること。
set -euo pipefail
a="${1:?A}"; b="${2:?B}"; out="${3:?出力}"; kind="${4:-crossfade}"; d="${5:-0.5}"
case "$kind" in crossfade) t=fade;; dissolve) t=dissolve;; blackout|fadeblack) t=fadeblack;; *) t="$kind";; esac
da=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$a")
off=$(awk -v x="$da" -v d="$d" 'BEGIN{printf "%.3f", x-d}')
aa=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$a" | wc -l)
ab=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$b" | wc -l)
if [ "$aa" -gt 0 ] && [ "$ab" -gt 0 ]; then
  ffmpeg -hide_banner -loglevel error -y -i "$a" -i "$b" -filter_complex \
   "[0:v][1:v]xfade=transition=${t}:duration=${d}:offset=${off},format=yuv420p[v];[0:a][1:a]acrossfade=d=${d}[a]" \
   -map "[v]" -map "[a]" "$out"
else
  ffmpeg -hide_banner -loglevel error -y -i "$a" -i "$b" -filter_complex \
   "[0:v][1:v]xfade=transition=${t}:duration=${d}:offset=${off},format=yuv420p[v]" -map "[v]" "$out"
fi
echo "出力: $out（$t, ${d}s, 開始 ${off}s）"
