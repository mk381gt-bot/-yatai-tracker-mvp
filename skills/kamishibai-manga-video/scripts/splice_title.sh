#!/bin/bash
# 完成動画の CUT 秒にタイトル動画を差し込む（メモリ不足を避けるため3分割→concat）
# 使い方: splice_title.sh 完成版.mp4 title.mp4 CUT秒 出力.mkv
set -e
F=$1; TITLE=$2; C=$3; OUT=$4; D=$(mktemp -d)
ffmpeg -v error -y -i "$F" -t $C -vf "fade=t=out:st=$(python3 -c "print($C-0.6)"):d=0.6" -c:v libx264 -crf 18 -preset fast -r 24 -c:a pcm_s16le -ar 44100 -ac 2 $D/p1.mkv
ffmpeg -v error -y -i "$TITLE" -c:v libx264 -crf 18 -preset fast -r 24 -pix_fmt yuv420p -c:a pcm_s16le -ar 44100 -ac 2 $D/p2.mkv
ffmpeg -v error -y -ss $C -i "$F" -vf "fade=t=in:st=0:d=0.5" -c:v libx264 -crf 18 -preset fast -threads 2 -r 24 -c:a pcm_s16le -ar 44100 -ac 2 $D/p3.mkv
printf "file 'p1.mkv'\nfile 'p2.mkv'\nfile 'p3.mkv'\n" > $D/cat.txt
ffmpeg -v error -y -f concat -safe 0 -i $D/cat.txt -c copy "$OUT"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"
