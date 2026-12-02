# 効果音づけの詳細

## overlay.yaml の書き方（時刻はエピソード全体の秒）

```yaml
episode: 2
target_lufs: -14
true_peak_db: -1.5        # WAV段階の上限。AAC化で約+0.7dB上がるので余裕を取る
layers:
  - {type: el, at: 0.75, length: 4, gain: 0.9, prompt: "huge close explosion, deep boom, shockwave, shattering glass windows, debris"}
  - {type: blast, start: 0.0, end: 10.4, at: 0.8, space: street, size: 1.2, gain: 1.3}
  - {type: el, at: 22.6, length: 3, influence: 0.75, gain: 1.1, slow: 0.85, prompt: "debris hitting a car, heavy metal thuds and windshield cracking"}
```

- `type: el`（ElevenLabs）：`prompt`, `length`（秒, ≤22）, `influence`（既定0.5、試聴採用分は0.75）, `variant`（同じ指示文で別テイク）, `gain`, `lowpass`/`highpass`（Hz）, `slow`（0.6=ピッチごと引き伸ばし）, `trim`, `fade_in`/`fade_out`, `pan`
- 合成の層（`blast` `fire_bed` `drone` `impact` `debris` `metal_screech` `siren` `rumble` `car_door` `car_interior` `hologram`）は `start`/`end` で区間、`at` で発生秒
  - `blast`：前兆の青い火花（2.2–9kHz）→ 130→30Hzのサブベース＋爆風＋破片 → 4タップの反射 → 炎とドローン。`space: street/underpass/elevated`、`size`、`muffle: true`（こもらせる）
  - `fire_bed`：`distant: true` で遠く、`fade: out` + `muffle: true` で「環境音が遠のく」
- 層を足し引きしたら `python -m pipeline.layer_sfx N <clean.mp4 か ユーザーの音付き動画>` で作り直し。0.5秒ごとの音量を出して、狙った山（爆発）が一番大きいか、静けさが意図どおりかを確認する

## 時刻の決め方

```bash
ffmpeg -v error -ss 20.5 -t 4 -i out/ep02/ep02_clean.mp4 \
  -vf "fps=3,scale=150:267,drawtext=text='%{pts\:hms\:20.5}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black,tile=12x1" \
  -frames:v 1 check.png
```
（`fontfile=` が要る環境もある）。車や人物の部分だけ見たいときは `crop=` を足す。

## 指示文のコツ（ElevenLabs Sound Effects）

- 短く、1つの出来事だけ。英語の方が安定
- 良かった例：
  - 群衆：`panicked crowd running toward and past the camera, many footsteps on asphalt, men and women screaming and shouting, close perspective`
  - 遠い悲鳴：`crowd of people screaming in panic in the distance after an explosion, wide city intersection`（＋`lowpass: 3500`）
  - 街の日常：`busy Tokyo pedestrian crossing ambience, electronic bird chirp crossing signal, people chatting, light traffic`
  - 静けさ：`quiet city street ambience, distant police and ambulance sirens, faint distant crowd`
  - 驚き：`young woman short startled gasp, close microphone`
  - 車（採用）：`car crash, two cars collide at high speed, loud metal crunch and glass shatter` / `car flips and lands on its roof, loud metal crash and scraping on asphalt` / `debris hitting a car, heavy metal thuds and windshield cracking`
  - スローの爆発：`massive building explosion, enormous deep boom and rumble, concrete debris`（＋`slow: 0.6, lowpass: 2500`）と、耳鳴り `high pitched ear ringing tinnitus after explosion, muffled hearing`
- 失敗例：`car explosion, gas tank exploding, car body ripping apart...` → 爆発音になり車に聞こえなかった。同じ瞬間に `impact` や爆発音も重ねていて埋もれた

## 試聴ファイル（audition.yaml）

```yaml
episode: 2
length: 3
influence: 0.75
slots:
  A: ["候補1の指示文", "候補2", "候補3"]
  B: [...]
```
`python -m pipeline.audition episodes/epXX_audition.yaml` → `out/epXX/epXX_audition.m4a` と対応表 `.json`。ユーザーが「Aは1か2、Bは2」のように答えたら、2つ選ばれた枠は別の場所（遠くの衝突など）にも使う。音声入力の誤変換（「シワは２」＝「Cは2」）に注意。

## 音量・ピーク

- 目標 −14 LUFS（YouTubeの基準）。大きすぎてもYouTube側で下げられるだけ
- ffmpeg標準AACは既定設定だと過渡部で1サンプルの跳ね（+3dB以上）や、音量を下げてもピークが上がる現象が出る。kit は `-aac_coder fast -aac_tns 0 -aac_pns 0` に固定し、AAC化後に実測して超えていれば音声だけ作り直す
- ユーザーの音に重ねるときは、ユーザー音声の平均音量に合わせて追加音を自動で揃える（無音の clean 版に重ねるときは揃えない）
