---
description: テンプレの4か所（フック／商品の見せ方／配色／最後の一言）だけ変えた案をまとめて書き出す
argument-hint: <compositionId> <variants.json>
---
# A/B案の一括書き出し

**元ID**: VT007, VT028, VT041
**状態**: `scripts/render_variants.mjs` で2案を書き出し、一覧HTMLができることをこのPCで確認済み。「当たりが見つかる」という効果は投稿者の主張で、**未検証**。

## 目的
部品化したテンプレで、少しずつ違う案を量産して比べる。

## 入力
`$ARGUMENTS`：Composition ID、variants.json（形は `templates/remotion/variants.example.json`）

## 手順
1. variants.json の各案で変えるのは `hook` / `productVisual` / `colorTheme` / `closingLine` だけにする（台本の差し替えなら `script` だけ。VT028）。
2. フックは `docs/vocab.md` の冒頭フック（手元を先に見せる／呼びかけ／結末を匂わせる）から選び、`hook_type` を書いておく。
3. Remotionプロジェクトのフォルダで `node <video-productionフォルダ>/scripts/render_variants.mjs <id> variants.json` を実行する。ブラウザが見つからないときは、環境変数 `REMOTION_BROWSER` にパスを入れる。
4. `out/variants/index.html` を開いて並べて見る。

## 確認方法
- 失敗0件で終わる
- 各案の `/check-export` が通る
- 配信や投稿はしない（反応を見るのはユーザーの判断）
