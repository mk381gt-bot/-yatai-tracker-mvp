# モーション・パラメータJSONの形式（元ID: VT004, VT006）

参考動画から取り出した動きを、次に使い回せる形で保存するための約束ごと。
保存先: `motion/params/<名前>.json`。チェック: `python3 scripts/validate_params.py <ファイル>`。
見本: `templates/motion-params.example.json`

| キー | 型 | 意味 |
|---|---|---|
| source | 文字列 | 参考動画のファイル名またはURL |
| fps | 数値 | 解析したfps |
| size | [幅, 高さ] | 座標の基準になる画面サイズ(px) |
| elements[].id | 文字列 | 要素ID（重複禁止） |
| elements[].role | 文字列 | 役割（タイトル帯・場面枠・字幕帯 など） |
| elements[].keyframes[].t | 秒 | 時刻（昇順） |
| keyframes[].x, y | px | 要素の中心座標 |
| keyframes[].scale / opacity / rotate | 数値 | 任意 |
| keyframes[].easing | linear / ease-in / ease-out / ease-in-out / spring / overshoot / step | 次のキーフレームまでの補間 |
| keyframes[].color | #RRGGBB | 任意 |

数値はモデルが画像を見て推定したもの。`scripts/optical_flow.py` の動き量と照らして明らかにずれていないか確認する。
