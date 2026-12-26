#!/bin/bash
# Blender(bpy)とフォントを用意する。Python 3.13 と npm が必要
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q bpy==5.3.1 fonttools skia-pathops
mkdir -p fonts .dl
(cd .dl && npm pack --silent @expo-google-fonts/cinzel@0.4.2 @expo-google-fonts/shippori-mincho@0.4.1 && for t in *.tgz; do mkdir -p "x_$t"; tar xf "$t" -C "x_$t"; done)
# 線の重なりを消す（残すと立体文字に切れ目が出る）
.venv/bin/python - <<'P'
import glob
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
for n in ('Cinzel_800ExtraBold', 'ShipporiMincho_700Bold'):
    f = TTFont(glob.glob(f'.dl/**/{n}.ttf', recursive=True)[0]); c = f.getBestCmap()
    removeOverlaps(f, sorted({c[ord(x)] for x in 'MIIPY THEATERミーピーシアター' if ord(x) in c}))
    f.save(f'fonts/{n}_clean.ttf')
P
rm -rf .dl
