# ブラウザゲームの手法集（クォータービューと横スクロール）

Codex向けの参考資料です。今の試作（単体HTML、Canvas 2D、状態＋命令→新状態＋出来事の純粋関数、タップ移動、自動戦闘）にそのまま足せる形でまとめています。
外部ライブラリは使いません。コードは全て素のJavaScriptで、Chromiumで動作確認済みです。

## 結論

- **キャラクターは「部品を関節でつないだ人形」を、数式とキーポーズで動かす。** コマ送りの絵を何枚も描く方式より素材が少なく、骨を継ぎ足すクラフトの仕組み（部品と接続口）と同じデータで動かせます。Godotにも同じ構造で移せます。
- **歩きの位相は時間ではなく移動距離で進める。** 足が滑って見えるのを防ぐ、最も効果の大きい一手です。
- **動きの個性は、時間配分（溜め、一撃、戻り）で出す。** 絵を増やさずに敵と味方を描き分けられます。
- **論理の位置と、画面に描く位置を分ける。** 出来事の列を順に再生する「演出の待ち行列」を挟むと、純粋関数の戦闘処理を変えずに動きを足せます。

---

## 1. 共通の土台

### 1-1. ゲームループ（固定の刻みで更新、一時停止と倍速に対応）

```js
const STEP = 1 / 60;
const clock = { acc: 0, last: 0, speed: 1, paused: false };

function frame(now) {
  const dt = Math.min((now - clock.last) / 1000, 0.1); // タブ復帰時の飛びを抑える
  clock.last = now;
  if (!clock.paused) {
    clock.acc += dt * clock.speed;
    while (clock.acc >= STEP) { update(STEP); clock.acc -= STEP; }
  }
  render();
  requestAnimationFrame(frame);
}
```

倍速は `clock.speed` を変えるだけです。下の補間や演出も全て `update(STEP)` の中で進めるので、一時停止と倍速が自動的に効きます。
`setTimeout` で演出の間を取ると、一時停止と倍速が効かなくなるので使いません。

### 1-2. 画面の解像度とタップ

```js
function fitCanvas(canvas) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2); // 3倍は重いので2倍で止める
  const r = canvas.getBoundingClientRect();
  canvas.width = Math.round(r.width * dpr);
  canvas.height = Math.round(r.height * dpr);
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); // 以後はCSSのpx単位で描ける
  return ctx;
}

function listenTap(canvas, onTap) {
  let down = null;
  canvas.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, t: e.timeStamp }; });
  canvas.addEventListener('pointerup', e => {
    if (!down) return;
    const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
    if (moved < 10 && e.timeStamp - down.t < 400) {       // 指のぶれは許し、なぞりは無視
      const r = canvas.getBoundingClientRect();
      onTap(e.clientX - r.left, e.clientY - r.top);
    }
    down = null;
  });
}
```

CSSは `canvas { touch-action: none; }`、高さは `100dvh` を使います。

### 1-3. なめらかに近づける、補間する

```js
// フレームレートに左右されない追従。kが大きいほど速い
const damp = (cur, target, k, dt) => cur + (target - cur) * (1 - Math.exp(-k * dt));

const ease = {
  linear: t => t,
  out: t => 1 - (1 - t) ** 3,                       // 速く出て、ゆっくり止まる
  in: t => t ** 3,                                  // ゆっくり出て、速く終わる
  inOut: t => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2),
  back: t => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2, // 少し行き過ぎて戻る
};
```

### 1-4. 補間の管理と、出来事の再生

```js
const tweens = [];

// obj の値を dur 秒かけて to へ。終わったら解決する Promise を返す
function tween(obj, to, dur, fn = ease.out) {
  return new Promise(resolve => {
    const from = {};
    for (const k in to) from[k] = obj[k];
    tweens.push({ obj, from, to, dur, t: 0, fn, resolve });
  });
}

function wait(sec) { const o = { v: 0 }; return tween(o, { v: 1 }, sec, ease.linear); }

function updateTweens(dt) {
  for (let i = tweens.length - 1; i >= 0; i--) {
    const w = tweens[i];
    w.t += dt;
    const k = Math.min(w.t / w.dur, 1), e = w.fn(k);
    for (const key in w.to) w.obj[key] = w.from[key] + (w.to[key] - w.from[key]) * e;
    if (k >= 1) { tweens.splice(i, 1); w.resolve(); }
  }
}

// 純粋関数が返した出来事の列を、順番に演出として再生する
async function playEvents(events, handlers) {
  for (const ev of events) {
    const h = handlers[ev.type];
    if (h) await h(ev);          // 同時に見せたい物は handler の中で Promise.all
  }
}
```

`update(STEP)` の中で `updateTweens(STEP)` を呼びます。
戦闘処理は「新しい状態」を即座に返し、画面は出来事の列を追いかけて再生するだけです。
早送りは `clock.speed` を上げれば足ります。

---

## 2. キャラクターの動かし方

### 2-1. 三つの方式

| 方式 | 内容 | 向き不向き |
|---|---|---|
| コマ送り | 動きごとに絵を何枚も描いて切り替える | 絵の味は最も出る。枚数が膨大。改造した従者ごとに描けない |
| 部品の人形 | 頭、胴、腕、脚を別の絵にして関節で回す | 素材が少ない。部品の差し替えが自由。**この企画に最適** |
| 数式だけ | 線や図形をその場で描く | 素材ゼロ。今の試作はこれ。絵の味は出にくい |

今の「線で描いた骨人形」は、部品の人形の骨組みとしてそのまま使えます。
各部品の描画を、線から手描きの画像に差し替えていけば、動きのコードは変えずに見た目だけ上がります。

### 2-2. 部品の定義と描画

親子関係（どこに付いているか）と、描く順番（どれが手前か）は別物です。
奥の腕は胴の子ですが、胴より先に描きます。先に全部品の位置を計算してから、順番どおりに描きます。

```js
// at: 親の座標系での取り付け位置。z: 描く順番（小さいほど奥）
// 親は必ず子より前に並べる
const HUMAN = [
  { id: 'body', parent: null,   at: [0, -16], z: 2, len: 14 },
  { id: 'head', parent: 'body', at: [0, -14], z: 3, len: 6 },
  { id: 'armB', parent: 'body', at: [-2, -12], z: 1, len: 11 },
  { id: 'armF', parent: 'body', at: [2, -12],  z: 5, len: 11 },
  { id: 'legB', parent: 'body', at: [-1, 0],   z: 0, len: 16 },
  { id: 'legF', parent: 'body', at: [1, 0],    z: 4, len: 16 },
];

// base: 足元の位置、向き、拡大を含む行列
function partMatrices(parts, pose, base) {
  const m = {};
  for (const p of parts) {
    const parent = p.parent ? m[p.parent] : base;
    m[p.id] = parent.translate(p.at[0], p.at[1]).rotate(pose[p.id] || 0); // 角度は度
  }
  return m;
}

function drawFigure(ctx, parts, pose, base, drawPart) {
  const m = partMatrices(parts, pose, base);
  const view = ctx.getTransform();
  for (const p of [...parts].sort((a, b) => a.z - b.z)) {
    ctx.setTransform(view.multiply(m[p.id]));
    drawPart(ctx, p);            // 原点が関節。ここに線や画像を描く
  }
  ctx.setTransform(view);
}

// 足元(x, y)、向き(1 か -1)、拡大率から base を作る
const figureBase = (x, y, facing = 1, scale = 1) =>
  new DOMMatrix().translate(x, y).scale(facing * scale, scale);

// 線で描く場合の例
function drawBone(ctx, p) {
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, p.id === 'body' || p.id === 'head' ? -p.len : p.len);
  ctx.stroke();
}
```

- 左右の向きは `facing` を -1 にするだけで反転します。絵は片方の向きだけ描けば足ります。
- 敵の左右非対称の鎧は、反転すると逆側に移ります。気になる場合は敵だけ反転用の部品表を持たせます。
- 画像に差し替えるときは、各画像に「関節の位置（支点）」を持たせ、`drawImage(img, -pivotX, -pivotY)` で描きます。
- クラフトで腕を増やす場合は、この表に `armF2` を足すだけです。接続口は `parent` と `at` で表せます。

### 2-3. 姿勢と歩き

姿勢は「部品名→角度」の表です。

```js
// phase は移動距離から作る（後述）
function walkPose(phase, amp = 1) {
  const s = Math.sin(phase), s2 = Math.sin(phase * 2);
  return {
    legF: 28 * s * amp, legB: -28 * s * amp,
    armF: -20 * s * amp, armB: 20 * s * amp,
    body: 3 * s2 * amp, head: -2 * s2 * amp,
  };
}

const IDLE = { legF: 0, legB: 0, armF: 4, armB: -4, body: 0, head: 0 };

// 二つの姿勢を混ぜる
function blendPose(a, b, t) {
  const out = {};
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
    out[k] = (a[k] || 0) * (1 - t) + (b[k] || 0) * t;
  }
  return out;
}
```

**位相を移動距離で進める。**

```js
const STRIDE = 14; // 一歩の長さ(px)。脚の長さと振り角から決める

function advanceWalk(ch, movedPx) {
  ch.phase = (ch.phase || 0) + (movedPx / STRIDE) * Math.PI;
}
```

時間で進めると、歩く速さを変えたときや坂道で足が地面を滑ります。
距離で進めれば、倍速でも遅い敵でも足と地面が合います。

上下の揺れは、足元の位置に `Math.abs(Math.sin(phase)) * 1.5` を引くと、一歩ごとに体が沈む動きになります。重い敵はこの値を大きく、味方は小さくします。

### 2-4. 状態の切り替え

```js
// dur が無い状態は続く。dur がある状態は終わると next へ移る
const STATES = {
  idle:       { pose: ch => IDLE },
  walk:       { pose: ch => walkPose(ch.phase) },
  anticipate: { dur: 0.6, next: 'strike',  pose: ch => ({ armF: -150, body: -12, legF: -10, legB: 14 }) },
  strike:     { dur: 0.1, next: 'recover', pose: ch => ({ armF: 60, body: 18, legF: 20, legB: -12 }) },
  recover:    { dur: 0.5, next: 'idle',    pose: ch => ({ armF: 30, body: 8 }) },
  hit:        { dur: 0.25, next: 'idle',   pose: ch => ({ body: -20, head: -15, armF: 40, armB: 40 }) },
};

const BLEND_TIME = 0.12; // 状態が変わるとき、前の姿勢からこの秒数で移る

function setState(ch, name) {
  ch.from = currentPose(ch);
  ch.state = name;
  ch.t = 0;
}

function currentPose(ch) {
  const target = STATES[ch.state].pose(ch);
  if (!ch.from) return target;
  const blendTime = ch.state === 'strike' ? 0.03 : BLEND_TIME; // 一撃だけは瞬時に
  return blendPose(ch.from, target, Math.min(ch.t / blendTime, 1));
}

function updateChar(ch, dt) {
  ch.t += dt;
  const def = STATES[ch.state];
  if (def.dur && ch.t >= def.dur) setState(ch, def.next);
}
```

- 敵は `anticipate 0.6 → strike 0.1 → recover 0.5`、味方は `0.15 → 0.08 → 0.2` のように、同じ仕組みで時間だけ変えます。
- 型（剣、弓、魔法）ごとの違いも、姿勢の表を差し替えるだけです。
- 梯子を上る姿勢は、歩きの腕と脚を上下に振る表を別に作り、位相を上った距離で進めます。

### 2-5. 手応えを足す小技

どれも数行で入り、見た目の印象が大きく変わります。

| 技 | やり方 |
|---|---|
| 溜めと行き過ぎ | 動く前に逆方向へ少し引く。止まるときは `ease.back` で少し行き過ぎて戻す |
| 伸び縮み | 着地や一撃の瞬間に `scale(1.15, 0.87)` を0.08秒。体積が変わらないよう縦横を逆に振る |
| 当たった瞬間の静止 | 命中時に `clock.speed` を0.05秒だけ0にする。重さが出る |
| 白く光る | 被弾した部品を1〜2フレーム白で描く |
| 足元の影 | 足元に楕円の影を描く。浮いて見えるのを防ぎ、ジャンプや落下の高さも伝わる |
| 画面の揺れ | 大きな一撃のときだけ、カメラを数px、0.15秒。多用しない |
| 遅れて付いてくる物 | 外套や肩布は、体の動きに少し遅れて追う（下の例） |

```js
// 布の先端が体に遅れて付いてくる。cloth.x, cloth.y を毎フレーム更新
function updateCloth(cloth, anchorX, anchorY, dt) {
  cloth.x = damp(cloth.x, anchorX, 10, dt);
  cloth.y = damp(cloth.y, anchorY + 10, 10, dt); // 少し下に垂れる
}
```

### 2-6. 列になって付いてくる

四骸と主人公の5人は、先頭が通った道筋をそのまま辿らせます。
先頭の位置を記録しておき、各自が「道筋を○px戻った地点」に立ちます。梯子や階段でも列が崩れません。

```js
const trail = [];

function recordTrail(x, y, mode) {
  const last = trail[trail.length - 1];
  if (!last || Math.hypot(x - last.x, y - last.y) >= 2) trail.push({ x, y, mode });
  if (trail.length > 800) trail.shift();
}

// 先頭から distBehind だけ道筋を戻った地点
function trailPoint(distBehind) {
  let d = 0;
  for (let i = trail.length - 1; i > 0; i--) {
    const a = trail[i], b = trail[i - 1];
    const seg = Math.hypot(a.x - b.x, a.y - b.y);
    if (d + seg >= distBehind) {
      const t = (distBehind - d) / seg;
      return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, mode: b.mode };
    }
    d += seg;
  }
  return trail[0] || null;
}
```

- 道筋を歩くのは目に見えない「先頭の点」にして、四骸2体、主人公、四骸2体をそれぞれ 0、23、46、69、92px 後ろに置きます。
- 各自の歩きの位相に `i * 1.3` ほどのずれを足すと、足並みが揃いすぎず、複製に見えなくなります。
- 止まったときは、後ろの者ほど少し遅れて止まります。記録した道筋を辿っているだけなので、自然にそうなります。

### 2-7. 砕けて、組み直る

四骸の見せ場です。

1. 砕ける瞬間、各部品の現在の位置と角度を取り出し、部品ごとに独立した物体にする。
2. それぞれに初速（外向き、少し上）と回転を与え、重力で落として床で止める。
3. 組み直るときは、各部品を元の取り付け位置へ `tween` で戻す。部品ごとに開始を0.05秒ずつずらすと、がしゃがしゃと組み上がって見える。
4. 全て戻ったら、通常の人形の描画に切り替える。

戦場起こし（敵が立ち上がって自軍になる）も同じ考え方で、倒れた姿勢から立ち姿勢へ `blendPose` で移し、その間に色を敵の色から自軍の色へ変えます。

### 2-8. 手描き風の線

- 線の揺らぎは、人物ごとに決めた種から作る乱数で付けます。毎フレーム乱数を変えると、ちらつきになります。
- 揺らす場合は1秒に6〜8回だけ種を切り替えます。昔の手描きアニメの線の震えに近くなります。
- 線の太さに強弱を付け、塗りを線から1pxほどずらします。

```js
// 種から決まる乱数。同じ種なら毎回同じ値
function seeded(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

// 1秒に7回だけ変わる種
const boilSeed = (baseSeed, timeSec) => baseSeed + Math.floor(timeSec * 7);
```

---

## 3. 横スクロール

### 3-1. 地図は「節点と辺」で持つ

足場は線分、梯子と階段は節点どうしを結ぶ辺です。
絵とは別に、歩ける場所だけをこの形で持ちます。

```js
const nav = {
  nodes: {
    a: { x: 100, y: 300 }, b: { x: 900, y: 300 },
    c: { x: 900, y: 620 }, d: { x: 200, y: 620 }, e: { x: 1500, y: 620 },
  },
  edges: [
    { a: 'a', b: 'b', type: 'walk' },
    { a: 'b', b: 'c', type: 'ladder' },
    { a: 'd', b: 'c', type: 'walk' },
    { a: 'c', b: 'e', type: 'walk' },
  ],
};
```

- 閉じた扉は辺に `locked: true`、一方通行（飛び降り）は `oneWay: true` を付けます。
- 階段は斜めの `walk` の辺として置けます。

### 3-2. タップした場所を床に吸着させる

```js
function nearestFloor(nav, px, py, maxDist = 40) {
  let best = null;
  for (const e of nav.edges) {
    if (e.type === 'ladder') continue;
    const a = nav.nodes[e.a], b = nav.nodes[e.b];
    const len2 = (b.x - a.x) ** 2 + (b.y - a.y) ** 2;
    const t = Math.max(0, Math.min(1, ((px - a.x) * (b.x - a.x) + (py - a.y) * (b.y - a.y)) / len2));
    const x = a.x + (b.x - a.x) * t, y = a.y + (b.y - a.y) * t;
    const d = Math.hypot(px - x, py - y);
    if (d <= maxDist && (!best || d < best.d)) best = { e, x, y, d };
  }
  return best; // 無ければ null。そのときは「行けない」の印を出す
}
```

### 3-3. 梯子を経由する道筋を探す

```js
// from, to は nearestFloor の戻り値と同じ形 { e, x, y }
function findRoute(nav, from, to) {
  if (from.e === to.e) return [{ x: to.x, y: to.y, type: to.e.type }];
  const dist2 = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);
  const adj = {};
  for (const e of nav.edges) {
    if (e.locked) continue;
    (adj[e.a] ??= []).push([e.b, e]);
    if (!e.oneWay) (adj[e.b] ??= []).push([e.a, e]);
  }
  const dist = {}, prev = {}, open = new Set(), done = new Set();
  for (const id of [from.e.a, from.e.b]) {
    dist[id] = dist2(from, nav.nodes[id]); prev[id] = null; open.add(id);
  }
  while (open.size) {
    let u = null;
    for (const id of open) if (u === null || dist[id] < dist[u]) u = id;
    open.delete(u); done.add(u);
    for (const [v, e] of adj[u] || []) {
      if (done.has(v)) continue;
      const nd = dist[u] + dist2(nav.nodes[u], nav.nodes[v]);
      if (dist[v] === undefined || nd < dist[v]) { dist[v] = nd; prev[v] = { id: u, e }; open.add(v); }
    }
  }
  let end = null, best = Infinity;
  for (const id of [to.e.a, to.e.b]) {
    if (dist[id] === undefined) continue;
    const total = dist[id] + dist2(nav.nodes[id], to);
    if (total < best) { best = total; end = id; }
  }
  if (end === null) return null; // 行けない

  // 各地点に「そこへ着くまでの移動の種類」を持たせる
  const pts = [{ x: to.x, y: to.y, type: to.e.type }];
  for (let id = end; id !== null;) {
    const p = prev[id];
    pts.unshift({ x: nav.nodes[id].x, y: nav.nodes[id].y, type: p ? p.e.type : from.e.type });
    id = p ? p.id : null;
  }
  return pts;
}
```

### 3-4. 道筋に沿って歩く

```js
// 戻り値は実際に進んだ距離。歩きの位相に使う
function stepAlong(ch, dt) {
  let move = ch.speed * dt, moved = 0;
  while (move > 0 && ch.route && ch.route.length) {
    const p = ch.route[0];
    const dx = p.x - ch.x, dy = p.y - ch.y, len = Math.hypot(dx, dy);
    ch.mode = p.type;                       // 'walk' か 'ladder'
    if (Math.abs(dx) > 0.01) ch.facing = dx > 0 ? 1 : -1;
    if (len <= move) {
      ch.x = p.x; ch.y = p.y; move -= len; moved += len; ch.route.shift();
    } else {
      ch.x += (dx / len) * move; ch.y += (dy / len) * move; moved += move; move = 0;
    }
  }
  return moved;
}
```

毎フレームの流れは次の通りです。

1. `moved = stepAlong(lead, dt)`
2. `recordTrail(lead.x, lead.y, lead.mode)`
3. 各自の位置を `trailPoint(i * 23)` から取る。
4. 各自の位相を、その者が実際に動いた距離で進める。
5. 動いていれば `walk`、止まっていれば `idle`。`mode` が `ladder` なら上りの姿勢。

梯子の上り下りは速さを歩きの6割ほどに落とすと、重みが出ます。

### 3-5. カメラ

```js
// view: 画面の幅と高さ。map: 地図の幅と高さ。layerY: その層の床の高さを返す関数
function updateCamera(cam, target, view, map, layerY, dt) {
  const lead = target.facing * view.w * 0.15;            // 進む先を広く見せる
  const wantX = target.x + lead - view.w / 2;
  const wantY = layerY(target.y) - view.h * 0.62;        // 縦は層の基準位置に寄せる
  if (Math.abs(wantX - cam.x) > 24) cam.x = damp(cam.x, wantX, 4, dt); // 小さな動きでは動かさない
  cam.y = damp(cam.y, wantY, 3, dt);
  cam.x = Math.max(0, Math.min(map.w - view.w, cam.x));
  cam.y = Math.max(0, Math.min(map.h - view.h, cam.y));
}
```

- 縦を人物の高さそのものに追従させると、階段の一段ごとに画面が上下します。層ごとの基準位置を返す `layerY` を挟みます。
- 梯子の途中は、上下の層の基準位置を進み具合で混ぜます。
- 描画は `ctx.translate(-Math.round(cam.x), -Math.round(cam.y))`。整数に丸めると線がにじみません。

### 3-6. 奥行き（多重スクロール）

```js
// factor: 0 は動かない遠景、1 は人物と同じ面、1より大きいと手前
function drawLayer(ctx, cam, factor, draw) {
  ctx.save();
  ctx.translate(-Math.round(cam.x * factor), -Math.round(cam.y * factor));
  draw(ctx);
  ctx.restore();
}
```

遠景0.3、中景0.6、人物の面1.0、手前の影絵1.3、の四層で十分です。
動かない層は、起動時に別のcanvasへ一度描いておき、毎フレームは `drawImage` で貼るだけにします。

### 3-7. 暗闇とお守りの光

暗闇を別のcanvasに塗り、光の部分だけをくり抜いて重ねます。

```js
function drawDarkness(ctx, darkCanvas, lights, w, h) {
  const d = darkCanvas.getContext('2d');
  d.globalCompositeOperation = 'source-over';
  d.clearRect(0, 0, w, h);
  d.fillStyle = 'rgba(6, 10, 16, 0.88)';
  d.fillRect(0, 0, w, h);
  d.globalCompositeOperation = 'destination-out';      // 以後の描画は穴を開ける
  for (const l of lights) {                            // 画面上の座標と半径
    const g = d.createRadialGradient(l.x, l.y, 0, l.x, l.y, l.r);
    g.addColorStop(0, 'rgba(0,0,0,1)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    d.fillStyle = g;
    d.beginPath(); d.arc(l.x, l.y, l.r, 0, Math.PI * 2); d.fill();
  }
  ctx.drawImage(darkCanvas, 0, 0, w, h);
}
```

- 敵の眼窩や封印の光は、暗闇を重ねた**後**に、`ctx.globalCompositeOperation = 'lighter'` で放射状のぼかしを描きます。暗闇の中でも光って見えます。
- `shadowBlur` はスマホで重いので使いません。ぼかした光の絵を一度作っておき、貼り付けます。
- 「通った場所は薄暗く見える」は、通過済みの区画に半径の大きい弱い光（中心の濃さ0.35ほど）を置けば実現できます。

---

## 4. クォータービュー

### 4-1. 座標の変換

論理の座標（マス目）と画面の座標を行き来する式です。

```js
const TW = 64, TH = 32; // 1マスの幅と高さ。2対1が基本

// マス(x, y)と高さzから、画面上の位置へ
const isoToScreen = (x, y, z = 0) => ({ sx: (x - y) * TW / 2, sy: (x + y) * TH / 2 - z });

// 画面上の位置から、マスの座標へ（タップの判定に使う）
const screenToIso = (sx, sy) => ({
  x: (sx / (TW / 2) + sy / (TH / 2)) / 2,
  y: (sy / (TH / 2) - sx / (TW / 2)) / 2,
});
```

**移動の補間は必ず論理の座標で行い、最後に画面へ変換します。**
画面の座標で補間すると、斜めの移動で速さが不揃いになり、前後の順番も狂います。

### 4-2. 前後の順番

奥から手前へ描きます。兵も建物の部品も同じ一覧に入れて並べ替えます。

```js
function sortForDraw(list) {
  return list.sort((a, b) => (a.x + a.y) - (b.x + b.y) || (a.z || 0) - (b.z || 0));
}
```

- 砦のような大きな物を1枚の絵で置くと、門の前と後ろで兵の重なりが狂います。壁、門、塔を別々の物体に分け、それぞれに足元の座標を持たせます。
- 地面、影、標的の印は、兵より先にまとめて描きます。並べ替えには入れません。

### 4-3. 向き

クォータービューの向きは4方向ですが、描くのは「手前向き」と「奥向き」の2つで足ります。左右は反転で作ります。

```js
// dx, dy: 論理の座標での移動方向
function isoFacing(dx, dy) {
  const sx = dx - dy;                 // 画面上で右へ動くか
  const sy = dx + dy;                 // 画面上で下（手前）へ動くか
  return { flip: sx < 0 ? -1 : 1, back: sy < 0 };
}
```

部品の人形なら、奥向きは「顔を描かない、盾と武器の描く順番を入れ替える」だけで作れます。

### 4-4. 部隊を動かす

10体の隊を5体の絵で表す場合の配置です。

```js
// マスの中での立ち位置
const SLOTS = [[-0.28, -0.28], [0.28, -0.28], [0, 0], [-0.28, 0.28], [0.28, 0.28]];

function unitFigures(unit) {
  const shown = Math.max(1, Math.ceil(unit.count / 2));  // 2体につき絵1つ
  return SLOTS.slice(0, shown).map((s, i) => ({
    x: unit.x + s[0], y: unit.y + s[1], phase: i * 1.3,
  }));
}
```

兵が減ると絵も減るので、損害が文字を読まなくても分かります。

**隊の移動**：`tween(unit, { x: 5, y: 3 }, 0.8, ease.inOut)` で論理の座標を動かし、各兵は立ち位置のずれを足して描きます。

**突きの攻撃**：標的の方向へ0.3マス踏み込み、戻します。

```js
async function lunge(unit, target) {
  const ox = unit.x, oy = unit.y;
  const dx = target.x - ox, dy = target.y - oy, len = Math.hypot(dx, dy) || 1;
  await tween(unit, { x: ox + dx / len * 0.3, y: oy + dy / len * 0.3 }, 0.12, ease.in);
  await tween(unit, { x: ox, y: oy }, 0.25, ease.out);
}
```

**矢**：論理の座標を直線で進め、高さだけ放物線にします。

```js
// t: 0から1。h: 山の高さ(px)
const arrowAt = (from, to, t, h = 40) => ({
  x: from.x + (to.x - from.x) * t,
  y: from.y + (to.y - from.y) * t,
  z: 4 * h * t * (1 - t),
});
```

矢の影を地面（z＝0の位置）に描くと、飛んでいる高さが伝わります。

**戦場起こし**：倒れた兵（横倒しの姿勢）を立ち姿勢へ `blendPose` で0.6秒かけて戻し、同時に色を敵の色から自軍の色へ変え、足元に緑の光の輪を広げます。カメラはこの間だけ寄せます。

### 4-5. カメラの寄り

```js
// 焦点(fx, fy)を画面の中心に保ったまま拡大する
function applyZoom(ctx, view, cam) {
  ctx.translate(view.w / 2, view.h / 2);
  ctx.scale(cam.zoom, cam.zoom);
  ctx.translate(-cam.fx, -cam.fy);
}
```

`await tween(cam, { zoom: 1.6, fx: 立ち上がる兵のsx, fy: 同sy }, 0.4)` で寄せ、演出の後に戻します。
普段は固定の構図にして、寄るのは戦場起こしだけにします。

---

## 5. 速さを保つ

| 項目 | やること |
|---|---|
| 動かない背景 | 起動時に別のcanvasへ描いておき、毎フレームは貼るだけ |
| 画面の外 | カメラの範囲と重ならない物は描かない |
| ぼかし | `shadowBlur` と `filter` は使わない。ぼかした絵を作り置きする |
| 解像度 | 端末の倍率は2倍までで止める |
| 文字 | canvasに毎フレーム文字を描かず、HUDと文章はHTMLの要素で重ねる |
| 座標 | 最終的な描画位置は整数に丸める |

---

## 6. Godotへ渡すときの対応

| この資料 | Godot |
|---|---|
| 部品の表と `drawFigure` | Node2Dの親子、またはSkeleton2DとBone2D |
| 姿勢の表、`blendPose` | AnimationPlayer、AnimationTreeの混合 |
| `STATES` | AnimationTreeの状態機械、または自前の状態機械 |
| `tween` | Tween（`create_tween`） |
| `playEvents` | `await` と信号 |
| `nav` と `findRoute` | AStar2D |
| `isoToScreen` | TileMapLayerの等角モード、`map_to_local` |
| 前後の順番 | Y Sort |
| 暗闇と光 | CanvasModulateとPointLight2D |
| 多重スクロール | Parallax2D |

渡すのはコードではなく、部品の表、姿勢の表、状態ごとの秒数、地図の節点と辺、の四つのデータです。これらをJSONにしておけば、そのまま読み込めます。

---

## 7. 既製の道具について

試作は今のまま素のCanvasで続けることをおすすめします。本制作はGodotへ移す方針なので、ブラウザ用のエンジンを覚える手間は回収できません。

参考として、ブラウザで同じことをする道具には次のようなものがあります。

- 描画の高速化：PixiJS
- ゲーム全体の枠組み：Phaser
- 補間と演出の時間管理：GSAP
- 部品の人形を専用の画面で作る：Spine、DragonBones

部品の人形を画面上で組んで動きを付けたくなった場合は、最後の種類の道具が該当します。Godotにも同じ考え方の機能が標準で入っています。
