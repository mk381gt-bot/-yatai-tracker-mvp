# ミーピーシアターのロゴ（レイトレーシング版）

金のエンブレムが2回転して止まり、光の帯が走る6秒の動画（1920×1080・24fps・音なし）を作るコード。
Blender（Cycles）で描き、ffmpegでつなぐ。

```
bash tools/miipy-logo/setup.sh    # 最初の1回だけ
bash tools/miipy-logo/render.sh   # 4コアCPUで約2時間
```

1コマだけの試し描き（`tools/miipy-logo` の中で実行）:

```
.venv/bin/python logo.py "[106]" 640 360 16 4 out_test
```

途中で強制終了したときは、書きかけの壊れたPNGが残ることがある。最後のコマを消してから `render.sh` を実行し直す。

`logo.py` の調整場所:

- 回転の速さと回数: `spin` の `-720`（角度）と `2.8`（止まる秒数）
- フラッシュの強さ: `k_=1+3.0*` の `3.0`
- 光の帯: `(t-3.3)/2.3`（始まる秒数と、かける秒数）
