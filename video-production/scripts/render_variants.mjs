#!/usr/bin/env node
// variants.json の各案を Remotion で順に書き出す（元ID: VT007, VT028）
// 使い方（Remotionプロジェクトのフォルダで）:
//   node <video-productionフォルダ>/scripts/render_variants.mjs <compositionId> <variants.json> [出力先=out/variants]
// variants.json の形: [{"name":"A","props":{"hook":"...","productVisual":"...","colorTheme":"...","closingLine":"..."}}, ...]
// 環境変数 REMOTION_BROWSER にブラウザのパスを入れると --browser-executable に渡す。
// 最後に一覧HTML（index.html）を作る。公開・投稿はしない。
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const [comp, file, outDir = "out/variants"] = process.argv.slice(2);
if (!comp || !file) {
  console.error("使い方: node render_variants.mjs <compositionId> <variants.json> [出力先]");
  process.exit(2);
}
const variants = JSON.parse(fs.readFileSync(file, "utf8"));
fs.mkdirSync(outDir, { recursive: true });
const browser = process.env.REMOTION_BROWSER ? ["--browser-executable", process.env.REMOTION_BROWSER] : [];
const rows = [];
let failed = 0;
for (const v of variants) {
  const safe = String(v.name).replace(/[^\w.-]/g, "_");
  const out = path.join(outDir, `${safe}.mp4`);
  const propsFile = path.join(outDir, `${safe}.props.json`);
  fs.writeFileSync(propsFile, JSON.stringify(v.props ?? {}, null, 2));
  console.log(`▶ ${v.name} → ${out}`);
  const r = spawnSync("npx", ["remotion", "render", comp, out, `--props=${propsFile}`, ...browser], { stdio: "inherit" });
  if (r.status !== 0) failed++;
  rows.push({ name: v.name, file: `${safe}.mp4`, ok: r.status === 0, props: v.props ?? {} });
}
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const html = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>variants</title><style>body{font-family:sans-serif;margin:12px}section{border:1px solid #ccc;border-radius:8px;padding:8px;margin:8px 0}video{width:100%;max-width:360px}pre{white-space:pre-wrap;font-size:12px}</style>
${rows.map((r) => `<section><h3>${esc(r.name)} ${r.ok ? "" : "（書き出し失敗）"}</h3>${r.ok ? `<video src="${esc(r.file)}" controls></video>` : ""}<pre>${esc(JSON.stringify(r.props, null, 2))}</pre></section>`).join("\n")}`;
fs.writeFileSync(path.join(outDir, "index.html"), html);
console.log(`一覧: ${path.join(outDir, "index.html")}（失敗 ${failed} 件）`);
process.exit(failed ? 1 : 0);
