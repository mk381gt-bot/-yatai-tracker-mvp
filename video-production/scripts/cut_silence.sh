#!/usr/bin/env bash
# 一定以上の長さの無音区間をカットする（元ID: VT039「0.5秒以上の無音区間を自動でカットして」）
# 使い方: scripts/cut_silence.sh <入力> <出力> [最小無音秒=0.5] [しきい値dB=-35] [残す余白秒=0.1]
# 映像付きでも音声のみでも可。カットした区間は <出力>.cuts.csv に残す。
set -euo pipefail
in="${1:?入力}"; out="${2:?出力}"; minsil="${3:-0.5}"; th="${4:--35}"; pad="${5:-0.1}"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
log=$(ffmpeg -hide_banner -i "$in" -af "silencedetect=n=${th}dB:d=${minsil}" -vn -f null - 2>&1)
# 残す区間 keep を計算（無音の前後に pad 秒を残す）
keep=$(echo "$log" | grep -oE 'silence_(start|end): [0-9.]+' | awk -v dur="$dur" -v pad="$pad" 'BEGIN{n=0}
  /start/{s=$2} /end/{e=$2; S[n]=s; E[n]=e; n++}
  END{ if(n==0){print "0," dur; exit}
    cur=0
    for(i=0;i<n;i++){ a=S[i]+pad; b=E[i]-pad; if(b<=a) continue; if(a>cur) print cur "," a; cur=b }
    if(cur<dur) print cur "," dur }')
echo "start_cut_after,end_cut_before" > "$out.cuts.csv"
echo "$log" | grep -oE 'silence_(start|end): [0-9.]+' | paste - - | awk '{print $2","$4}' >> "$out.cuts.csv"
has_v=$(ffprobe -v error -select_streams v -show_entries stream=index -of csv=p=0 "$in" | wc -l)
expr=$(echo "$keep" | awk -F, '{printf "%sbetween(t,%s,%s)", (NR>1?"+":""), $1, $2}')
if [ "$has_v" -gt 0 ]; then
  ffmpeg -hide_banner -loglevel error -y -i "$in" -vf "select='${expr}',setpts=N/FRAME_RATE/TB" -af "aselect='${expr}',asetpts=N/SR/TB" "$out"
else
  ffmpeg -hide_banner -loglevel error -y -i "$in" -af "aselect='${expr}',asetpts=N/SR/TB" "$out"
fi
nd=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out")
echo "元の尺 ${dur}s → カット後 ${nd}s（カット区間: $out.cuts.csv）"
