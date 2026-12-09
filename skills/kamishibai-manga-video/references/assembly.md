# 組み立て・エンディング・BGM・音量・タイトル

## 画像の受け取り
- Drive のフォルダにコマ番号付きで置いてもらう（例 `24a_6.1s.jpg`＝コマ24の1枚目、6.1秒）。
- 一覧シート（ffmpeg の tile）を作って全体を見て、整合性をチェック：乗り降りの向き、時間帯、服装、小道具の左右。
  - 左右だけおかしい絵は `hflip` で直せる（文字が入っていない場合のみ）。それ以外は Codex に修正を回す。

## 組み立て
- 各コマを zoompan（ゆっくりズーム）で1クリップずつ書き出し → xfade 0.4 秒でつなぐ → ナレーションを載せる。
- CapCut/Canva で仕上げたいときは「部品一式」：コマ別の動画・音声・SRT。切る位置は**累積フレーム数**で決める（`round(終了*24) - round(開始*24)`）。クリップごとに丸めるとずれが溜まる（1.2秒ずれた実例あり）。

## エンディングとラジオ
- 曲はフルで使う。ラジオ（リスナーの手紙を DJ が読む）は**間奏の位置**に重ね、その区間だけ曲を 0.3 倍に下げる（前後0.5秒でなめらかに）。
- ラジオ原稿は本編のテーマをなぞる別の家族の話（例：15年会っていなかった母からの電話）。最後は「さて、次のお便り……」で切る。

## BGM
- ElevenLabs Music で場面ごとに3曲程度（夜の車内／手紙・回想／夜明け）。インスト指定。
- 各曲を −24〜−25 LUFS にそろえ、adelay で場面の頭に置き、afade でつなぐ。
- セリフに合わせて自動で下げる：`sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500`（キー＝本編音声）。

## 音量 −14 LUFS（2パス）
```
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null -
ffmpeg -i video.mkv -i mix.wav -filter_complex "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=..:measured_TP=..:measured_LRA=..:measured_thresh=..:offset=..:linear=true,aresample=48000[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -movflags +faststart out.mp4
```
最後に `ebur128` で −14 前後を確認。

## オープニングタイトル
- 冒頭のフック（例：「……見つけた。」）の直後に入れる。黒地＋明朝の白文字＋短い効果音（5〜6秒）。
- 長い動画を1本の filter_complex で trim するとメモリ不足で落ちる（exit 137）。**前・タイトル・後ろの3本に分けて書き出し、concat demuxer でつなぐ**。前はフェードアウト0.6秒、後ろはフェードイン0.5秒。
- タイトルを入れた分、後ろの BGM の位置とチャプターの時刻がずれる。全部ずらす。
- つなぎ目の前後数秒のコマを抜き出して目で確認。
