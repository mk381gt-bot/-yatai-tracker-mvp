---
description: 参考動画の動きを、座標・速度・イージングのパラメータJSONとシーン構造にして保存する
argument-hint: <参考MP4> <保存名>
---
# 動きをパラメータとして保存する

**元ID**: VT004, VT003
**状態**: 形式チェック（validate_params.py）と動き量の計算（optical_flow.py）は確認済み。モデルが画像から読み取る座標の精度は**未検証**。

## 目的
同じ参考動画を何度も見直さなくて済むよう、再利用できる数値データにする。

## 入力
`$ARGUMENTS`：参考MP4、保存名

## 手順
1. `motion/params/<保存名>.json` が既にあれば、まずそれを読む（見直しを省く）。
2. `scripts/scene_detect.sh` で場面に分け、`scenes.csv` の label 列を目で見て埋める。
3. `scripts/extract_frames.sh <参考> 30` で抜き出し、要素ごとに主な時刻の座標・大きさ・不透明度・色を読み取る。
4. `python3 scripts/optical_flow.py <参考> -o motion/params/<保存名>.flow.json` で動き量を出し、加速と減速の区間をイージング名に当てはめる。
5. `docs/motion-params-schema.md` の形式で `motion/params/<保存名>.json` に保存する。

## 確認方法
- `python3 scripts/validate_params.py motion/params/<保存名>.json` が OK になる
- 数値の一部（主な時刻の座標）を、抜き出したフレームで見直したと報告に書く
