#!/bin/bash
# 全144コマを4分割で描き、動画にする（4コアCPUで約2時間）。途中で止まっても、描けたコマは飛ばして再開する
set -e
cd "$(dirname "$0")"
mkdir -p out
for k in 0 1 2 3; do
  .venv/bin/python logo.py "[f for f in range($k,144,4) if not os.path.exists(f'out/{f:04d}.png')]" 1920 1080 24 1 out > "out/$k.log" 2>&1 &
done
wait
n=$(ls out/*.png | wc -l)
[ "$n" = 144 ] || { echo "コマが足りません: $n/144。もう一度実行してください"; exit 1; }
ffmpeg -loglevel error -y -framerate 24 -i out/%04d.png -vf "noise=alls=3:allf=t,format=yuv420p" -c:v libx264 -crf 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart miipy_logo_1080p.mp4
