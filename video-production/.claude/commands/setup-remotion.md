---
description: Remotionのプロジェクトを作って、書き出しまで動くか確かめる
argument-hint: [プロジェクト名=my-video]
---
# Remotion環境の準備

**元ID**: VT012
**状態**: 2026-12-14 にこのクラウド環境で確認済み：`npx create-video --yes --blank` → `npx remotion skills add`（.claude/skills/ に remotion-* が入った）→ `npx remotion render` での書き出し。Remotion 4.0.550。`npm run dev`（Studio）はブラウザ画面が要るので**未検証**。

## 目的
参考動画の再現・テンプレ化に使うRemotionプロジェクトを用意する。

## 入力
`$ARGUMENTS`：プロジェクト名

## 手順
1. `node -v` で Node.js を確かめる。
2. `npx create-video@latest --yes --blank <名前>`（記事の5行のうちの1行目）
3. `cd <名前> && npm install`
4. 必要なら `npx remotion skills add`。入るスキルは使う前に中身を読む（全権限で動くため）。
5. 動作確認：`npx remotion render <CompositionId> out/test.mp4`。ブラウザが無いと言われたら `--browser-executable <chromeのパス>` を付ける。
6. **ライセンス**：Remotionは「3人までのチームは無料」と表示される。会社で使うなら有料ライセンスが要る場合があるので、ユーザーに確認する（購入はしない）。

## 確認方法
`scripts/check_export.sh out/test.mp4` が通る。
