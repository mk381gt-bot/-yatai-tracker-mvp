#!/usr/bin/env bash
# 参考動画からフレームを連番PNGで抽出する（元ID: VT001, VT011）
# 使い方: scripts/extract_frames.sh <動画> [fps=10] [出力先=frames/<動画名>] [幅=640]
# 時系列順のPNGと、各ファイルの時刻を書いた index.csv を出力する。
set -euo pipefail
in="${1:?動画ファイルを指定してください}"
fps="${2:-10}"
name="$(basename "${in%.*}")"
out="${3:-frames/$name}"
width="${4:-640}"
mkdir -p "$out"
ffmpeg -hide_banner -loglevel error -y -i "$in" -vf "fps=${fps},scale=${width}:-2" "$out/%05d.png"
n=$(ls "$out"/*.png | wc -l)
{ echo "file,time_sec"; i=0; for f in "$out"/*.png; do
    awk -v i="$i" -v fps="$fps" -v f="$(basename "$f")" 'BEGIN{printf "%s,%.3f\n", f, i/fps}'; i=$((i+1)); done; } > "$out/index.csv"
echo "抽出: $n 枚 → $out （index.csv に時刻）"
