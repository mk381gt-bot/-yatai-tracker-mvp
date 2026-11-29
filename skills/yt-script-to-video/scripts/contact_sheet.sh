#!/usr/bin/env bash
# 動画から一定間隔でコマを抜き出し、1枚の一覧画像にする（素材チェック用）
# 使い方: contact_sheet.sh <video.mp4> <out.png> [fps=0.6] [tile=3x2]
set -e
in="$1"; out="$2"; fps="${3:-0.6}"; tile="${4:-3x2}"
ffprobe -v error -show_entries format=duration:stream=width,height -of compact "$in"
ffmpeg -v error -y -i "$in" -vf "fps=${fps},scale=480:-1,tile=${tile}" -frames:v 1 "$out"
echo "$out"
