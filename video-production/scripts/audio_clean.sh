#!/usr/bin/env bash
# 声の音を整える: ノイズ除去 → ディエッサー → コンプレッサー → ラウドネス正規化（元ID: VT040）
# 使い方: scripts/audio_clean.sh <入力> <出力> [目標LUFS=-14]
# 各段の強さは下の変数で調整。効果の良し悪しは耳で確認すること（このスクリプトは処理と数値測定まで）。
set -euo pipefail
in="${1:?入力}"; out="${2:?出力}"; lufs="${3:--14}"
NR="afftdn=nf=-25"                                     # ノイズ除去（サーという雑音）
DS="deesser=i=0.4"                                     # ディエッサー（サ行の刺さり）
CP="acompressor=threshold=-18dB:ratio=3:attack=10:release=200"  # コンプレッサー（音量差をならす）
LN="loudnorm=I=${lufs}:TP=-1.5:LRA=11"                 # ラウドネス正規化
measure(){ ffmpeg -hide_banner -i "$1" -af loudnorm=I=${lufs}:print_format=summary -f null - 2>&1 | grep -E 'Input Integrated' | awk '{print $3}'; }
before=$(measure "$in")
has_v=$(ffprobe -v error -select_streams v -show_entries stream=index -of csv=p=0 "$in" | wc -l)
if [ "$has_v" -gt 0 ]; then vopt=(-c:v copy); else vopt=(); fi
ffmpeg -hide_banner -loglevel error -y -i "$in" -af "${NR},${DS},${CP},${LN}" "${vopt[@]}" -ar 48000 "$out"
after=$(measure "$out")
echo "ラウドネス: 処理前 ${before} LUFS → 処理後 ${after} LUFS（目標 ${lufs}）"
