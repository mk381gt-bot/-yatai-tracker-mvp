---
description: 完コピしたRemotionプロジェクトを、数値で調整できる部品（コンポーネント）に分ける
argument-hint: <Remotionプロジェクトのパス>
---
# Remotion部品化

**元ID**: VT006, VT008
**状態**: 「propsを変えると見た目が変わる」ことの確認方法は、このPCで確かめた（templates/remotion/AdTemplate.tsx を2案書き出して目視）。複雑な演出を分けた結果の質は**未検証**。

## 目的
1本で終わらせず、テロップ・場面転換を次の動画で使い回せる部品にする。

## 入力
`$ARGUMENTS`：Remotionプロジェクトのパス

## 手順
1. 役割ごとに分ける単位を決める（タイトル帯・場面枠・字幕帯など）。人物の演技アニメは無理に部品にしない。
2. `src/components/<役割>.tsx` に部品を、`src/params/<役割>.json` に数値（位置・速度・イージング・色）を置く。
3. 部品は数値をpropsで受け取る。`Composition` の `defaultProps` に、今の値を入れる。
4. 別の値を入れた props JSON を1つ作る。

## 確認方法
- `npx remotion render <id> a.mp4` と `--props=<別の値>.json` の b.mp4 を書き出す
- 同じ時刻のフレームを抜き出して見比べ、見た目が変わったことを確認する（変わらないpropsは配線ミス）
