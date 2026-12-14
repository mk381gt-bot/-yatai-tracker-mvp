#!/usr/bin/env bash
# 場面の切り替わりを検出し、シーン一覧CSVと各シーン先頭のサムネイルを出す（元ID: VT004, VT014）
# 使い方: scripts/scene_detect.sh <動画> [しきい値=0.3] [出力先=scenes/<名前>]
# ラベル付け（何の場面か）はこのCSVとサムネイルを見て行う。
set -euo pipefail
in="${1:?動画}"; th="${2:-0.3}"; name="$(basename "${in%.*}")"; out="${3:-scenes/$name}"
mkdir -p "$out"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
ts=$(ffmpeg -hide_banner -i "$in" -vf "select='gt(scene,${th})',showinfo" -an -f null - 2>&1 | grep -o 'pts_time:[0-9.]*' | cut -d: -f2)
starts=$(printf "0\n%s\n" "$ts" | sed '/^$/d')
echo "scene_id,start_sec,end_sec,dur_sec,thumb,label" > "$out/scenes.csv"
i=1; prev=""
for s in $starts $dur; do
  if [ -n "$prev" ]; then
    id=$(printf "S%03d" $i)
    ffmpeg -hide_banner -loglevel error -y -ss "$prev" -i "$in" -frames:v 1 -vf scale=320:-2 "$out/$id.png"
    awk -v id="$id" -v a="$prev" -v b="$s" 'BEGIN{printf "%s,%.3f,%.3f,%.3f,%s.png,\n", id, a, b, b-a, id}' >> "$out/scenes.csv"
    i=$((i+1))
  fi
  prev="$s"
done
echo "シーン数: $((i-1)) → $out/scenes.csv（label 列は空。目視して埋める）"
