# Midjourney 画像・動画プロンプトの作り方と、素材チェックの基準

ネフィリム動画（神話×人類史、静かなドキュメンタリー調）を作ったときに実際に起きた失敗と、効いた対策をまとめたもの。テーマが変わっても、AI素材で「静かで写実的な」動画を作るときはほぼそのまま当てはまる。

## 目次
1. 画像プロンプトの基本形
2. よく起きる失敗と対策
3. 動画化（Animate）の指示
4. 素材チェックの見方
5. 場面の種類別テンプレート

## 1. 画像プロンプトの基本形

- 英語で書く。末尾に `--ar 16:9 --v 7 --style raw`（写実寄り・落ち着いた絵）
- 全カット共通の色指定を入れる: `cinematic, muted earth tones, volumetric fog`
- 参照画像はURLで貼らず、Midjourneyの入力欄に**登録**して使う（SKILL.md 段階2）
  - 色味・質感を揃える → **スタイル参照**（筆マーク）。全カット共通
  - 同じ人物・服装を揃える → **オムニ参照**。人物が出るカットだけ（生成時間が約2倍）
- 構図まで揃えたい連作は、元画像を**画像プロンプト**として登録する（強さは `--iw 1.5`）
- `--no` は5語程度まで（多いと効きが弱まる）
- サムネ用だけは `--style raw` を外してコントラスト強め

## 2. よく起きる失敗と対策

| 起きたこと | 原因になりやすい言葉 | 対策 |
|---|---|---|
| 巨人がロボット・機械になる | colossal, giant, glowing | `--no robot, armor, glowing eyes`。「人の体」「fur clothing」を明記 |
| 怪物化（触手・溶ける・筋肉ムキムキ・魔王の角） | monster, giant, oni | 「giant」を使わず `an unusually large man, head and shoulders taller than the villagers` と比較対象付きで書く |
| 大きくなりすぎる | giant, towering, figure | すぐ横に普通の人を立たせる。`about 7 feet tall` まで具体化 |
| 村が燃える・パニック | campfires, firelight | `one small cooking fire` と数を限定、`peaceful`、`--no burning, fire destruction` |
| 時代に合わない物（電柱、シルクハット、パーカー、現代都市） | — | 生成後に必ず隅まで見る。`--no modern clothing, power lines, hat` |
| 顔が猿・ゴリラ・ビッグフットになる | hairy, fur, large | 顔は霧や影で隠す: `face hidden in fog / in shadow`、後ろ姿にする |
| フィギュア風・ミニチュア風になる | スタイル参照の誤爆 | 参照画像を外して作り直す |
| 『アダムの創造』そっくり | two hands reaching | 神の連想が困るなら手の質感を変える／別案を採用 |
| 黒い帯が付く | — | `--no black bars`。付いたら cropdetect で切る |

## 3. 動画化（Animate）の指示

- 基本は **Low motion** の **Manual**。人物が写るカットは必ず Low（High だと形が崩れる）
- 1本約5〜10秒。長さが足りなければ編集でスロー（0.5〜0.7倍）か Extend
- **Midjourneyの動画は後半で暴走しやすい**（怪物化、爆発、カメラが回り込む、顔が大写しになる）。前半の数秒だけ使う前提で考える
- 暴走を抑える言い回し:
  - `the X stays completely still, no transformation, no glowing`
  - `static shot` / `very slow push-in`
  - `face remains hidden in shadow`
  - `hands keep their shape, without touching`
  - `aged paper texture stays fixed`（絵巻・写本風の質感を保つ）
  - `no people running, no camera movement`
- 「消えていく」動きは雰囲気が出る: `slowly steps back and disappears into the mist`
- ユーザーが別の画像から動画化してしまうことがよくある。届いた動画が「採用した画像」から作られているか必ず確かめる

## 4. 素材チェックの見方

届いた動画は `scripts/contact_sheet.sh` で1.7秒ごと（fps=0.6）のコマ一覧にして見る。同じファイルの再送もあるので `md5sum` で照合する。

判定の観点（テーマに照らして）:
1. テーマと合うか（例：「神でも怪物でもない、実在した誰か」なら怪物・魔王・ロボットは不可）
2. 時代考証（現代の物が写っていないか、隅まで）
3. 形の崩れ（指の本数、人数が途中で減る、顔の変形）
4. 後半の暴走（何秒目からおかしくなるか → 「0〜N秒だけ使える」と秒数で伝える）
5. 色味が他のカットと揃うか（ずれていれば編集で補正できるか）
6. 解像度・黒帯・音声トラックの有無

伝え方: 「採用／不採用／前半0〜N秒だけ使える」をまず言い、理由を短く。不採用なら直したプロンプトか動きの指示を必ず添える。決まった素材は表（場面番号・ファイル名・使う秒数）で積み上げていく。

## 5. 場面の種類別テンプレート

**オープニング（象徴的な引きの絵）**
```
A lone colossal humanoid silhouette standing on a distant misty hilltop at dusk, three small ancient human figures in the foreground seen from behind, looking up at it, vast barren landscape, deep indigo sky with faint gold light on the horizon, cinematic, muted earth tones, volumetric fog, mysterious and quiet, negative space on the right --ar 16:9 --v 7 --style raw
```

**出会い・共存（写実）**
```
Ice age Eurasian steppe at twilight, a small group of Homo sapiens sitting around a campfire, in the foreground a robust Neanderthal man half hidden behind a rock, quietly watching them, tense but peaceful first encounter, photorealistic, cinematic, muted earth tones, volumetric fog --ar 16:9 --v 7 --style raw
```

**象徴・抽象（DNAなど）**
```
Two hands reaching toward each other across darkness, one Homo sapiens hand and one broader archaic human hand, faint glowing DNA strands weaving between them, abstract and symbolic, cinematic lighting, dark background --ar 16:9 --v 7 --style raw
```

**古文書・写本風（伝承の場面）**
```
Ancient Near Eastern desert mountains, enormous figures walking in the far distance among the ridges, small villages below, painted like a weathered ancient manuscript illustration, sepia and dark red tones --ar 16:9 --v 7 --style raw
```

**日本の伝承（山・霧）**
```
Ancient Japanese mountain forest of tall cedar trees in thick morning fog, a traveler in a straw hat stops on a stone path, deeper in the forest stands an unusually large man, broad and hairy, rough animal-skin clothing, face hidden in fog, calm and still, mysterious, cinematic --ar 16:9 --v 7 --style raw --no monster, horns, giant, armor, fire
```

**「実際の姿 → 語られた姿 → 伝説」の3段変化（同じ構図で）**
1. 実際: `...one tall hairy human figure about twice the height of an adult man stands still, villagers watching quietly from a distance, no destruction... --no burning houses, panic, monster, giant scale, black bars`
2. 語られた姿（絵巻風）: 1の画像を画像プロンプトとして登録＋`--iw 1.5`、`depicted as an oni from Japanese folklore, painted like an old Japanese emakimono scroll, aged paper texture`
3. 伝説: `the stranger has become a colossal giant towering over the huts, villagers small and frozen in awe`
写実→古い絵→映画的、と質感を変えると「語られるうちに変わった」が見た目で伝わる。

**サムネイル用**
```
A colossal human silhouette standing in the mist on a distant ridge at dusk, three tiny ancient people on a cliff edge in the foreground looking up at it, strong orange backlight behind the giant, deep teal sky, high contrast, minimal composition, giant placed on the left third, large empty dark space on the right for title text --ar 16:9 --v 7 --no monster, horns, glowing eyes, text
```
