# 毎日どこか爆発する街（仮題）— 縦型30秒AI連続ドラマ 制作パイプライン

YouTube Shorts / TikTok / Reels 向け、9:16・1話30秒の実写風AI連続ドラマを
**エピソードYAMLを書く → 素材を置く → 1コマンドで完成MP4** にするための仕組み。

```
python -m pipeline.build_episode 3        # 第3話を組み立て → out/ep03/ep03_final.mp4
```

## 必要なもの
- Python 3.10+ / `numpy` `pyyaml` `pillow`（`pip install numpy pyyaml pillow`）
- `ffmpeg`（libass / libx264 / aac 付き）
- 日本語フォント（既定は IPAGothic。`series.yaml` の `subtitle.font` で変更）
- ElevenLabs（セリフTTS）：`ELEVENLABS_API_KEY` 環境変数。**モデルは必ず `eleven_v4`**（設定が違う・生成失敗時はエラーで停止。音声なしで組む時だけ `--no-tts`）

## フォルダ構成
```
series.yaml            シリーズ共通の固定仕様（解像度・音声規格・セーフゾーン・キャラ外見/声）
episodes/ep01〜03.yaml 各話の絵コンテ（カット・モーション・SFXレイヤー・セリフ）
episodes/_template.yaml 第4話以降の雛形
prompts/ep03_prompts.md 第3話の画像/動画生成プロンプト＋別エージェントのビジュアル固定案
feedback/              公開後の反応メモ（維持率・コメント考察 → 次話へ反映）
assets/epXX/           素材置き場（画像・動画はGit管理外）
pipeline/              スクリプト群
out/                   出力（Git管理外）
```

## 素材の置き方
各話の `assets/epXX/` に `cut1.jpg` `cut2.jpg` `cut3.jpg`（静止画）と、動画化したものがあれば `cut1.mp4` などを置く。
**動画があれば動画を優先、無ければ静止画からモーション生成、どちらも無ければラベル付きプレースホルダー**で通しを作るので、素材が揃う前でも尺・字幕・音の確認ができる。

本セッション生成済みアセットの対応：

| 元ファイル | 置き先 |
|---|---|
| watermarked_img_3544153900947123291.jpg | assets/ep01/cut1.jpg |
| watermarked_img_17509938760558950004.jpg（主人公基準画像） | assets/ep01/cut2.jpg |
| watermarked_img_1931339180303709967.jpg | assets/ep01/cut3.jpg |
| watermarked_img_16270790896747327596.jpg | assets/ep02/cut1.jpg |
| ep2_cut1 の**SFX無し**元動画 | assets/ep02/cut1.mp4 |
| watermarked_img_11003000159217274307.jpg | assets/ep02/cut2.jpg |
| watermarked_img_3497968820659741674.jpg | assets/ep02/cut3.jpg |

## パイプラインの中身

| スクリプト | 役割 |
|---|---|
| `build_episode.py` | 1話の組み立て全体。カット規格化 → 炸裂検出 → SFX → セリフ → 字幕 → 暗転 → マスタリング → mux |
| `motion.py` | 静止画→動画（push_in / pull_out / pan_up / pan_right / static、炸裂フラッシュ＋減衰シェイク、ホログラム青発光、赤青パトライト、車内照明チラつき）。AI動画の 9:16・fps・尺合わせ |
| `detect_blast.py` | フレーム平均輝度＋明部輝度の上昇量から炸裂フレームを自動特定 |
| `sfx.py` | numpyだけで作る効果音シンセ。爆破は仕様の4レイヤー（前兆スパーク2.2–9kHz＋吸い込み／130→30Hzサブドロップ＋爆風＋パン付きクラックル／0.14・0.31・0.58・0.95sマルチタップLPディレイ／LFO炎＋SFドローン）。他に hologram, siren, car_door, car_interior, metal_screech, impact(ガラス), rumble, debris, fire_bed, drone |
| `auto_sfx.py` | **汎用版**：任意の爆発動画に自動爆破SFXを付ける（`python -m pipeline.auto_sfx in.mp4 --space underpass`） |
| `tts.py` | キャラ別セリフ音声。`audio:` 指定の収録音声 ＞ ElevenLabs v4 TTS（キャッシュあり）。`fx: radio` で通信機越しの声 |
| `subtitles.py` | Shortsセーフゾーン対応ASS（下部UIと右アイコン列を回避）＋話数テロップ、アップロード用SRT |
| `mix.py` | セリフ中のSFXダッキング、ゆるいコンプ、音量合わせ、4倍オーバーサンプリングのトゥルーピークリミッター |
| `new_episode.py` | 第N話の雛形＋前話の反応メモを作成 |

### 出力規格
1080x1920（`series.yaml` で 704x1280 も可）/ 30fps / H.264 High / yuv420p / faststart、
AAC 48kHz ステレオ 192kbps、トゥルーピーク ≦ 約 −0.7dBTP（AACエンコード後）、ラウドネス 約 −14 LUFS。

出力ファイル: `out/epXX/epXX_final.mp4`、`epXX.srt`、`epXX.ass`、`epXX_mix.wav`、`epXX_report.json`（炸裂検出時刻・信頼度・セリフタイミング）

### 単体ツール
```
python -m pipeline.detect_blast clip.mp4 --csv luma.csv     # 炸裂時刻と輝度カーブ
python -m pipeline.auto_sfx clip.mp4 -o clip_sfx.mp4         # 爆発動画にSFXだけ付ける
python -m pipeline.tts hero "どうなってる？ 何があった？" -o test.wav
```

## 第4話以降の作り足し（アジャイル運用）
1. 公開48時間後に `feedback/epXX.md` に維持率の谷・スワイプ離脱・コメント考察を記入
2. `python -m pipeline.new_episode 4 --title "…"` で雛形作成
3. 反応を見てカットのセリフ・新キャラ・爆発の種類を書き、新キャラは `series.yaml` の `characters` に外見固定文と voice_id を追加
4. 素材生成 → `assets/ep04/` → `python -m pipeline.build_episode 4`

シリーズ鉄則（テンプレートに記載）：①0〜数秒で必ず爆発（青白い電撃スパーク入り） ②1話ごとに1人ずつ人物が増える ③ラストは短い一言で暗転 ④爆発の真相は第3話まで明かさない
