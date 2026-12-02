# 第3話 生成プロンプト（静止画3カット＋動画化）

第3話は主人公が登場しないため、**別エージェントのビジュアルをここで確定**させる回。
カット2で生成した中から1枚を「エージェント基準画像」として `assets/ep03/agent_ref.jpg` に保存し、
カット3と第4話以降は必ずその画像を参照画像（キャラクター参照 / Omni Reference 等）に指定する。

共通末尾（`series.yaml` の `style_suffix`）：
```
photorealistic, cinematic film still, vertical 9:16 composition, shot on 35mm, dusk city lighting,
shallow depth of field, realistic fire and thick black smoke mixed with unnatural pale-blue electric
sparks, high detail, no text, no watermark
```

## 別エージェント ビジュアル固定案

| 案 | 内容 | ねらい |
|---|---|---|
| **A（採用・series.yaml 記載）** | 30代前半、短めツーブロック黒髪、無精髭、色褪せたオリーブのフィールドジャケット＋グレーのパーカー、黒カーゴ、左眉に細い傷、黒タクティカルグローブ | 主人公（コート/都会的）・相棒（ジャケット/端正）と被らない「現場叩き上げ」。「しぶとい男」としてコメントで愛称がつきやすい |
| B | 30代半ば、オールバック、ネイビーのスリーピース、ネクタイを緩めている、銀縁眼鏡 | 「組織側の人間」感。主人公たちと敵対/協力の両方に振れる |

固定英語記述（案A）：
```
Japanese man in his early 30s, short undercut black hair, light stubble, faded olive-green field jacket
over a grey hoodie, black cargo pants, a thin scar on his left eyebrow, worn black tactical gloves
```
※ 第1話の主人公と同じ「左腕の銀の腕時計」を**さりげなく**付けるかどうかで考察の方向が変わる。
  付ける → 「同じ組織？」、付けない → 「主人公と別系統」。まずは**付けない**で出し、コメント次第で第4話以降に判明させる余地を残すのがおすすめ。

---

## カット1（0〜10秒）：高架電車の爆発・脱線

**画像プロンプト**
```
Vertical 9:16 wide shot from street level looking up at an elevated railway across a wide Japanese city
avenue at dusk. A silver commuter train is crossing the viaduct and its middle car coupling explodes in
a massive fireball, the car jumping off the rails and tilting, sparks and debris raining down onto the
street below. Realistic orange fire and thick black smoke, but bursts of unnatural pale-blue electric
arcs crawling along the overhead catenary wires and the train body. Pedestrians in the foreground
silhouetted, turning away. Wet asphalt reflecting the fire, traffic lights, Japanese shop signs blurred.
```
+ style_suffix

**動画化プロンプト（Kling / Runway / Veo 等）**
```
The elevated train moves left to right; at about 2 seconds the coupling between cars explodes with a
blinding flash, blue electric arcs run along the overhead wires, the car derails and tilts, debris falls,
smoke billows upward. Camera: slight handheld, small shake on the explosion. Realistic, no slow motion.
```
- 爆発の瞬間は **2秒前後** に来るように生成（`episodes/ep03.yaml` の `blast_at: 2.0`。実際は輝度解析で自動検出）
- ネガティブ：`cartoon, anime, text, logo, train company logo, deformed train, extra rails`
- 実在の鉄道会社ロゴ・車両デザインに寄せない（汎用の銀色通勤電車）

## カット2（10〜20秒）：車内で揺れと閃光に巻き込まれるエージェント（初登場・基準画像）

**画像プロンプト**
```
Vertical 9:16 medium close-up inside a commuter train car at dusk. A Japanese man in his early 30s,
short undercut black hair, light stubble, faded olive-green field jacket over a grey hoodie, worn black
tactical gloves, a thin scar on his left eyebrow, is thrown sideways while gripping a hanging strap.
The windows behind him shatter outward in a burst of glass shards lit by an orange explosion flash,
pale-blue electric sparks arcing from the ceiling lights, other passengers blurred and falling,
the car interior tilted at a dutch angle, motion blur on the debris, his face sharp and in focus,
gritted teeth.
```
+ style_suffix

**動画化プロンプト**
```
Violent shaking, the car tilts, the man is thrown against the seats, windows shatter at 1 second,
ceiling lights flicker and spark blue, glass fragments fly past the camera. Handheld chaotic camera.
```
- 衝撃ピークは **0.8秒・3.6秒**（ガラス割れSFXと合わせる）

## カット3（20〜30秒）：煙と瓦礫から立ち上がる

**画像プロンプト**
```
Vertical 9:16 low-angle shot. Among smoke and twisted wreckage of a derailed train on a city street at
night, the same Japanese man (early 30s, short undercut black hair, stubble, faded olive-green field
jacket over grey hoodie, black tactical gloves, scar on left eyebrow) slowly rises to his feet from the
rubble, covered in dust and small cuts, one hand on his shoulder, wincing but unbelievably intact.
Burning debris behind him, embers floating, faint pale-blue sparks still flickering on a broken
overhead wire above. Rim light from the fire, dark smoke, emergency lights far in the background.
```
+ style_suffix ／ **参照画像：カット2で確定した agent_ref.jpg**

**動画化プロンプト**
```
He slowly pushes himself up from the rubble and stands, rubbing his shoulder, embers drifting,
smoke moving, the camera slowly tilts up following him. Calm after chaos.
```
- セリフ「痛てて。なんなんだよ。」は 25秒（カット内5.0秒）から。立ち上がり切るのがその直前になるように

---

## 生成後の配置

```
assets/ep03/cut1.jpg   # カット1 静止画
assets/ep03/cut1.mp4   # カット1 動画（任意。あれば静止画より優先）
assets/ep03/cut2.jpg
assets/ep03/cut2.mp4
assets/ep03/cut3.jpg
assets/ep03/cut3.mp4
assets/ep03/agent_ref.jpg  # 別エージェント基準画像
```
→ `python -m pipeline.build_episode 3`
