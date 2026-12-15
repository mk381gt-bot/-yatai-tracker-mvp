# 黒曜の迷宮（ONYX LABYRINTH）

スマホのブラウザで遊べる、Wizardry風の一人称3DダンジョンRPG。`index.html` の1ファイルだけで動きます（外部から読むのは Google Fonts の DotGothic16 だけ）。

- 画像はすべて Canvas で描画、音はすべて Web Audio API で合成
- セーブは localStorage（街・フィールド・迷宮の中でセーブ可。迷宮内のセーブは入口から再開）

## あそびかた
`index.html` をブラウザで開く。最初のタップで音が鳴り始めます。

PCのキーボード操作：
- 迷宮：↑/W 前へ、↓/S 後ろへ、←/A・→/D 向きを変える、Q/E 左右へ平行移動、M 地図
- フィールド：矢印キーで移動、Enter で街・迷宮に入る
- メッセージ：Enter / Space / Z で次へ
