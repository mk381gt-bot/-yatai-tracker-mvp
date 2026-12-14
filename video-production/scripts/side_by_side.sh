#!/usr/bin/env bash
# 参考と再現を同じ時刻で左右に並べた比較動画と、指定時刻の比較画像を作る（元ID: VT002）
# 使い方: scripts/side_by_side.sh <参考.mp4> <再現.mp4> [出力=compare.mp4] [比較画像を作る秒(カンマ区切り) 例: 1,5,18]
set -euo pipefail
ref="${1:?参考動画}"; rec="${2:?再現動画}"; out="${3:-compare.mp4}"; times="${4:-}"
H=540
ffmpeg -hide_banner -loglevel error -y -i "$ref" -i "$rec" -filter_complex \
 "[0:v]scale=-2:${H},setsar=1,drawtext=text='REF %{pts\\:hms}':x=10:y=10:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.5[a];\
  [1:v]scale=-2:${H},setsar=1,drawtext=text='REC %{pts\\:hms}':x=10:y=10:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.5[b];\
  [a][b]hstack=inputs=2:shortest=1[v]" -map "[v]" -an -c:v libx264 -pix_fmt yuv420p "$out"
echo "比較動画: $out"
if [ -n "$times" ]; then
  IFS=',' read -ra ts <<< "$times"
  for t in "${ts[@]}"; do
    png="${out%.*}_t${t}.png"
    ffmpeg -hide_banner -loglevel error -y -ss "$t" -i "$out" -frames:v 1 "$png"
    echo "比較画像: $png"
  done
fi
