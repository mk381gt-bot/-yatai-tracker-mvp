#!/usr/bin/env bash
# 書き出したMP4の機械的チェック（元ID: VT013, VT027）
# 使い方: scripts/check_export.sh <動画> [期待する縦横比 例 9:16] [音声 yes|no] [出力先=check/<名前>]
# 機械で判定できる項目（縦横比・音声の有無・尺・先頭/末尾が真っ黒でないか）を判定し、
# 先頭・末尾・等間隔のフレームを書き出す。文字のはみ出しなどは書き出した画像を人/AIが目視する。
set -uo pipefail
in="${1:?動画}"; want_ar="${2:-}"; want_audio="${3:-}"
name="$(basename "${in%.*}")"; out="${4:-check/$name}"; mkdir -p "$out"
w=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of default=nw=1:nk=1 "$in" | head -1)
h=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of default=nw=1:nk=1 "$in" | head -1)
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
na=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$in" | wc -l)
fail=0
echo "| 項目 | 結果 | 根拠 |"; echo "|---|---|---|"
if [ -n "$want_ar" ]; then
  aw=${want_ar%:*}; ah=${want_ar#*:}
  if [ $((w*ah)) -eq $((h*aw)) ]; then r=OK; else r=NG; fail=1; fi
  echo "| 縦横比 $want_ar | $r | ${w}x${h} |"
else echo "| 縦横比 | 参考 | ${w}x${h}（期待値未指定） |"; fi
has=$([ "$na" -gt 0 ] && echo yes || echo no)
if [ -n "$want_audio" ]; then
  if [ "$has" = "$want_audio" ]; then r=OK; else r=NG; fail=1; fi
  echo "| 音声の有無(期待 $want_audio) | $r | 音声トラック $na 本 |"
else echo "| 音声の有無 | 参考 | 音声トラック $na 本 |"; fi
echo "| 尺 | 参考 | ${dur} 秒 |"
ffmpeg -hide_banner -loglevel error -y -i "$in" -frames:v 1 "$out/first.png"
ffmpeg -hide_banner -loglevel error -y -sseof -0.1 -i "$in" -update 1 "$out/last.png"
for p in first last; do
  ymax=$(ffmpeg -hide_banner -i "$out/$p.png" -vf signalstats,metadata=print:key=lavfi.signalstats.YMAX -f null - 2>&1 | grep -o 'YMAX=[0-9]*' | head -1 | cut -d= -f2)
  if [ "${ymax:-0}" -gt 30 ]; then r=OK; else r="要確認"; fi
  echo "| ${p}フレームが真っ黒でない | $r | YMAX=${ymax:-?}（$out/$p.png） |"
done
ffmpeg -hide_banner -loglevel error -y -i "$in" -vf "fps=1/$(awk -v d="$dur" 'BEGIN{s=d/6; if(s<0.5)s=0.5; printf "%.3f", s}'),scale=480:-2,tile=3x2" -frames:v 1 "$out/contact.png"
echo
echo "目視用: $out/first.png $out/last.png $out/contact.png（文字・図形のはみ出しはこれで確認）"
echo "注意: 画像を書き出しただけでは目視済みではない。見た画像名を報告に書くこと。"
exit $fail
