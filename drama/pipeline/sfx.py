"""プロシージャル効果音シンセ（numpyのみ・外部素材不要）

すべて 48kHz ステレオ float32 (N, 2) を返す。
爆破SFXは仕様書の4レイヤー構成：
  1. 前兆      : 高周波の電気スパーク(2.2k〜9kHz BPF) + 爆発直前の空気吸い込み
  2. インパクト : 130Hz→30Hz サブベースドロップ + 爆風ノイズ + ステレオパン付き火花・破片クラックル
  3. 空間残響  : マルチタップ・ローパスディレイ (0.14 / 0.31 / 0.58 / 0.95 s)
  4. テール    : 炎の燃焼音（LFO揺らぎローパスノイズ） + 低いSFサスペンスドローン
"""
from __future__ import annotations

import numpy as np

SR = 48000

# ---------------------------------------------------------------- DSP helpers


def _n(sec: float) -> int:
    return max(0, int(round(sec * SR)))


def fft_filter(x: np.ndarray, lo: float | None = None, hi: float | None = None, order: int = 2) -> np.ndarray:
    """バターワース相当の振幅特性をFFT領域で掛ける（ゼロ位相）。x: (N,) or (N,C)"""
    n = x.shape[0]
    nfft = 1 << int(np.ceil(np.log2(max(2, n * 2))))  # 循環畳み込みの回り込みを防ぐ
    f = np.fft.rfftfreq(nfft, 1 / SR)
    h = np.ones_like(f)
    if hi:
        h /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        h /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    if x.ndim == 1:
        return np.fft.irfft(np.fft.rfft(x, nfft) * h, nfft)[:n]
    return np.fft.irfft(np.fft.rfft(x, nfft, axis=0) * h[:, None], nfft, axis=0)[:n]


def fft_convolve(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    n = x.shape[0]
    nfft = 1 << int(np.ceil(np.log2(n + ir.shape[0])))
    return np.fft.irfft(np.fft.rfft(x, nfft, axis=0) * np.fft.rfft(ir, nfft, axis=0), nfft, axis=0)[:n]


def pan(mono: np.ndarray, p: float | np.ndarray = 0.0) -> np.ndarray:
    """定パワーパン p: -1(左)〜+1(右)"""
    th = (np.asarray(p) + 1) * np.pi / 4
    return np.stack([mono * np.cos(th), mono * np.sin(th)], axis=-1)


def env_exp(n: int, attack: float, decay: float) -> np.ndarray:
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-np.maximum(t - attack, 0) / decay)


def fade(n: int, kind: str | None, length: float | None = None) -> np.ndarray:
    if not kind:
        return np.ones(n)
    ramp = np.linspace(0, 1, n) if length is None else np.clip(np.arange(n) / _n(length), 0, 1)
    ramp = ramp ** 1.5
    return ramp if kind == "in" else ramp[::-1]


def place(buf: np.ndarray, sig: np.ndarray, at: float) -> None:
    """buf の at 秒位置に sig を加算（はみ出しはカット）"""
    i = _n(at)
    if i >= buf.shape[0]:
        return
    if i < 0:
        sig, i = sig[-i:], 0
    m = min(sig.shape[0], buf.shape[0] - i)
    buf[i:i + m] += sig[:m]


def stereo_noise(rng: np.random.Generator, n: int, corr: float = 0.3) -> np.ndarray:
    a, b, c = rng.standard_normal((3, n))
    return np.stack([a * (1 - corr) + c * corr, b * (1 - corr) + c * corr], axis=-1)


def brown(rng: np.random.Generator, n: int) -> np.ndarray:
    x = np.cumsum(rng.standard_normal(n))
    x = fft_filter(x, lo=15)
    return x / (np.abs(x).max() + 1e-9)


def norm_peak(x: np.ndarray, peak: float) -> np.ndarray:
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x


def crackle(rng: np.random.Generator, n: int, rate_start: float, rate_end: float,
            lo: float = 1500, burst_ms: tuple[float, float] = (2, 8)) -> np.ndarray:
    """ステレオパン付きの火花・破片クラックル（減衰する密度のインパルス列）"""
    t = np.arange(n) / SR
    rate = rate_start * (rate_end / rate_start) ** (t / max(t[-1], 1e-3))
    hits = rng.random(n) < rate / SR
    amps = rng.random(n) ** 2.5 * hits
    p = rng.uniform(-0.95, 0.95, n)
    train = pan(amps, p)
    k = _n(burst_ms[1] / 1000)
    kern = rng.standard_normal(k) * np.exp(-np.arange(k) / _n(burst_ms[0] / 1000 + 1e-4))
    out = fft_convolve(train, np.stack([kern, kern], -1))
    return fft_filter(out, lo=lo, hi=11000)


def reverb_diffuse(x: np.ndarray, rng: np.random.Generator, rt: float = 1.2, wet: float = 0.2,
                   hi: float = 5000) -> np.ndarray:
    n = _n(rt)
    t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t * 6.9 / rt)[:, None]
    ir = fft_filter(ir, hi=hi)
    ir /= np.sqrt((ir ** 2).sum(axis=0)) + 1e-9
    return x * (1 - wet) + fft_convolve(x, ir) * wet * 2.5


SPACES = {
    # 仕様の4タップ。空間ごとにゲインと最終ローパスを変える
    "street":    {"gains": (0.42, 0.32, 0.22, 0.14), "lp": (7000, 4500, 2800, 1700), "rt": 1.4},
    "underpass": {"gains": (0.55, 0.42, 0.30, 0.20), "lp": (5000, 3200, 2000, 1200), "rt": 1.9},
    "elevated":  {"gains": (0.45, 0.36, 0.26, 0.18), "lp": (6500, 4000, 2500, 1500), "rt": 1.7},
}
TAPS = (0.14, 0.31, 0.58, 0.95)


def multitap(x: np.ndarray, space: str = "street") -> np.ndarray:
    """マルチタップ・ローパスディレイ（ビル街・高架下の反射）"""
    cfg = SPACES.get(space, SPACES["street"])
    out = x.copy()
    for i, (d, g, lp) in enumerate(zip(TAPS, cfg["gains"], cfg["lp"])):
        tap = np.zeros_like(x)
        place(tap, fft_filter(x, hi=lp), d)
        # 反射ごとに左右へ振る
        side = 1 if i % 2 == 0 else -1
        tap[:, 0] *= 1 - 0.35 * side
        tap[:, 1] *= 1 + 0.35 * side
        out += tap * g
    return out

# ---------------------------------------------------------------- generators


def fire(rng: np.random.Generator, n: int, lfo_hz: float = 0.35) -> np.ndarray:
    """炎の燃焼音：LFOでカットオフが揺らぐローパスノイズ + 低域のうねり + はぜる音"""
    t = np.arange(n) / SR
    w = stereo_noise(rng, n, 0.4)
    dark = fft_filter(w, hi=260)
    bright = fft_filter(w, hi=1400)
    wobble = fft_filter(rng.standard_normal(n), hi=1.5)
    wobble /= np.abs(wobble).max() + 1e-9
    lfo = np.clip(0.5 + 0.35 * np.sin(2 * np.pi * lfo_hz * t) + 0.25 * wobble, 0, 1)[:, None]
    roar = dark * (1 - lfo) * 1.8 + bright * lfo * 0.8
    rumble = fft_filter(stereo_noise(rng, n, 0.8), hi=90) * 2.5
    pops = crackle(rng, n, 9, 6, lo=900, burst_ms=(3, 12)) * 3.0
    return norm_peak(roar + rumble + pops, 0.5)


def drone(rng: np.random.Generator, n: int) -> np.ndarray:
    """低いSFサスペンスドローン（デチューンした低音 + 不協和の高音うなり）"""
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for f0, amp in ((55.0, 1.0), (55.37, 0.9), (82.6, 0.45), (58.3, 0.3)):
        for h in range(1, 7):  # のこぎり波を数倍音で近似
            sig += amp * np.sin(2 * np.pi * f0 * h * t + h) / h
    sig = fft_filter(sig, hi=320)
    sig *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t)
    eerie = 0.06 * np.sin(2 * np.pi * 932.3 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t)) \
        + 0.04 * np.sin(2 * np.pi * 987.8 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * t + 1))
    st = np.stack([sig * 0.95 + eerie, sig + eerie * 0.8], -1)
    st += fft_filter(stereo_noise(rng, n, 0.2), lo=200, hi=900) * 0.05
    return norm_peak(st, 0.35)


def spark_precursor(rng: np.random.Generator, n: int) -> np.ndarray:
    """前兆：高周波の電気スパーク（2.2k〜9kHz BPF）＋ジジッというアーク音。後半ほど密になる"""
    t = np.arange(n) / SR
    T = max(t[-1], 1e-3)
    band = fft_filter(stereo_noise(rng, n, 0.5), lo=2200, hi=9000, order=3)
    # バースト状ゲート：密度が爆発へ向けて上がる
    density = 3 + 40 * (t / T) ** 2
    gate = np.zeros(n)
    i = 0
    while i < n:
        i += int(SR / density[min(i, n - 1)] * rng.uniform(0.3, 1.7))
        if i >= n:
            break
        L = int(SR * rng.uniform(0.008, 0.07))
        g = rng.uniform(0.3, 1.0)
        seg = np.minimum(L, n - i)
        gate[i:i + seg] = np.maximum(gate[i:i + seg], g * np.exp(-np.arange(seg) / (L / 3)))
    gate = fft_filter(gate, hi=400)
    # アークのブザー（電源周波数の倍音）
    buzz = np.sign(np.sin(2 * np.pi * 120 * t)) * 0.5
    buzz = fft_filter(buzz, lo=500, hi=3500)
    arc = (band + buzz[:, None] * 0.6) * gate[:, None]
    swell = (0.35 + 0.65 * (t / T) ** 1.5)[:, None]
    return norm_peak(arc * swell, 0.32)


def air_suck(rng: np.random.Generator, n: int) -> np.ndarray:
    """爆発直前の空気吸い込み（逆再生的に膨らむ、カットオフ上昇ノイズ）"""
    t = np.arange(n) / SR
    T = max(t[-1], 1e-3)
    w = stereo_noise(rng, n, 0.6)
    lo_v, hi_v = fft_filter(w, hi=350), fft_filter(w, hi=3500)
    x = (t / T) ** 2.2
    sig = lo_v * (1 - x)[:, None] + hi_v * x[:, None]
    env = (t / T) ** 3
    return norm_peak(sig * env[:, None], 0.35)


def impact_core(rng: np.random.Generator, n: int, size: float = 1.0) -> np.ndarray:
    """インパクト：130→30Hz サブベースドロップ + 爆風ノイズ + 火花・破片クラックル"""
    t = np.arange(n) / SR
    sweep = 1.2 * size
    f = 130 * (30 / 130) ** np.clip(t / sweep, 0, 1)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.004, 0.85 * size)
    sub = np.tanh(sub * 1.6)  # 軽く歪ませて小型スピーカーでも聴こえる倍音を足す
    w = stereo_noise(rng, n, 0.25)
    blast = fft_filter(w, hi=4500) * (env_exp(n, 0.003, 0.30) + 0.18 * env_exp(n, 0.02, 1.6 * size))[:, None]
    body = brown(rng, n)[:, None] * np.array([1, 0.9]) * env_exp(n, 0.006, 0.9 * size)[:, None]
    debris = crackle(rng, n, 260, 8, lo=1600) * env_exp(n, 0.002, 1.4 * size)[:, None]
    out = pan(sub, 0) * 0.95 + blast * 0.33 + body * 0.55 + debris * 5.0
    return out


def blast(rng: np.random.Generator, n: int, at: float, space: str = "street", size: float = 1.0) -> np.ndarray:
    """4レイヤー爆破SFX一式。at = 炸裂時刻（秒）"""
    buf = np.zeros((n, 2))
    pre = max(0.25, at - 0.03)
    # 1. 前兆（炸裂の30ms前で切って「間」を作る）
    place(buf, spark_precursor(rng, _n(pre)), 0)
    suck_len = min(0.9, pre)
    place(buf, air_suck(rng, _n(suck_len)), pre - suck_len)
    # 2+3. インパクト＋空間残響
    imp = impact_core(rng, n - _n(at), size)
    imp = multitap(imp, space)
    imp = reverb_diffuse(imp, rng, rt=SPACES.get(space, SPACES["street"])["rt"], wet=0.22)
    place(buf, norm_peak(imp, 1.0), at)
    # 4. テール（炸裂+0.42s〜）：炎 + ドローン
    t0 = at + 0.42
    m = n - _n(t0)
    if m > 0:
        tail = fire(rng, m) * 0.9 + drone(rng, m) * 0.9
        tail *= fade(m, "in", 1.2)[:, None]
        place(buf, tail, t0)
    return buf


def hologram(rng: np.random.Generator, n: int, at: float) -> np.ndarray:
    """腕時計ホログラム起動：上昇チャープ + デジタルブリップ + 持続ハム"""
    buf = np.zeros((n, 2))
    L = _n(0.35)
    t = np.arange(L) / SR
    f = 500 * (2600 / 500) ** (t / t[-1])
    chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(L) * 0.25
    place(buf, pan(chirp, 0), at)
    for k in range(14):
        bl = _n(rng.uniform(0.015, 0.05))
        tt = np.arange(bl) / SR
        fr = rng.choice([1320, 1760, 2093, 2637, 3136])
        blip = np.sin(2 * np.pi * fr * tt) * np.hanning(bl) * rng.uniform(0.04, 0.1)
        place(buf, pan(blip, rng.uniform(-0.5, 0.5)), at + 0.3 + k * rng.uniform(0.03, 0.09))
    m = n - _n(at + 0.2)
    if m > 0:
        tt = np.arange(m) / SR
        hum = sum(np.sin(2 * np.pi * 120 * h * tt) / h for h in (1, 2, 3, 5))
        hum *= 0.035 * (1 + 0.3 * np.sin(2 * np.pi * 6 * tt)) * fade(m, "in", 0.4)
        shimmer = fft_filter(rng.standard_normal(m), lo=6000, hi=12000) * 0.02 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * tt))
        place(buf, pan(hum + shimmer, 0.1), at + 0.2)
    return buf


def siren(rng: np.random.Generator, n: int, distant: bool = True) -> np.ndarray:
    """パトカーのウェイル（上下にスイープ）。遠方＝ローパス＋反射"""
    t = np.arange(n) / SR
    f = 650 + 650 * (0.5 - 0.5 * np.cos(2 * np.pi * t / 3.2))
    f *= 1 - 0.01 * t / max(t[-1], 1)  # わずかなドップラー降下
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    st = pan(sig, -0.3)
    if distant:
        st = multitap(fft_filter(st, hi=1800), "street") * 0.6
    return norm_peak(st, 0.3)


def car_door(rng: np.random.Generator, n: int, at: float, close: bool = False) -> np.ndarray:
    buf = np.zeros((n, 2))
    L = _n(0.5)
    t = np.arange(L) / SR
    latch = fft_filter(rng.standard_normal(L), lo=2000) * env_exp(L, 0.0005, 0.006) * 0.6
    thunk = np.sin(2 * np.pi * (95 if close else 140) * t) * env_exp(L, 0.002, 0.09 if close else 0.05)
    body = fft_filter(rng.standard_normal(L), hi=700) * env_exp(L, 0.002, 0.07) * (1.2 if close else 0.5)
    sig = latch + thunk * (0.9 if close else 0.4) + body
    place(buf, pan(sig, 0.25), at)
    return buf


def car_interior(rng: np.random.Generator, n: int) -> np.ndarray:
    t = np.arange(n) / SR
    rumble = fft_filter(stereo_noise(rng, n, 0.7), hi=140) * 1.5
    idle = sum(np.sin(2 * np.pi * 28 * h * t + h) / h for h in (1, 2, 3, 4)) * 0.12
    return norm_peak(rumble + idle[:, None], 0.22)


def metal_screech(rng: np.random.Generator, n: int, at: float, dur: float = 2.8) -> np.ndarray:
    """鉄の軋み・脱線音：揺らぐ複数の部分音 + スティックスリップAM + 帯域ノイズ"""
    buf = np.zeros((n, 2))
    L = _n(dur)
    t = np.arange(L) / SR
    sig = np.zeros(L)
    for _ in range(5):
        f0 = rng.uniform(900, 3400)
        drift = fft_filter(rng.standard_normal(L), hi=3)
        drift /= np.abs(drift).max() + 1e-9
        f = f0 * (1 + 0.06 * drift - 0.08 * t / dur)
        sig += np.sin(2 * np.pi * np.cumsum(f) / SR) * rng.uniform(0.3, 1)
    am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rng.uniform(35, 55) * t + 3 * np.sin(2 * np.pi * 2.1 * t)))
    am = fft_filter(am, hi=300)
    grind = fft_filter(rng.standard_normal(L), lo=700, hi=4500) * 0.6
    env = np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.9, 0, 1) ** 1.3
    out = (sig * am * 0.35 + grind) * env
    st = pan(out, np.linspace(-0.5, 0.5, L))
    place(buf, reverb_diffuse(norm_peak(st, 0.45), rng, rt=1.2, wet=0.25), at)
    return buf


def impact(rng: np.random.Generator, n: int, at: float, glass: bool = True) -> np.ndarray:
    """車内の衝撃：低いドスン + 破裂ノイズ + ガラスの割れ"""
    buf = np.zeros((n, 2))
    L = min(n, _n(2.5))
    t = np.arange(L) / SR
    f = 75 * (35 / 75) ** np.clip(t / 0.5, 0, 1)
    thump = np.tanh(2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(L, 0.003, 0.35))
    crash = fft_filter(stereo_noise(rng, L, 0.3), hi=3000) * env_exp(L, 0.002, 0.18)[:, None]
    sig = pan(thump, 0) * 0.9 + crash * 0.6
    if glass:
        g = np.zeros((L, 2))
        shatter = fft_filter(stereo_noise(rng, L, 0.2), lo=2500, hi=12000) * env_exp(L, 0.001, 0.22)[:, None]
        g += shatter * 1.4
        for _ in range(90):
            fr = rng.uniform(2800, 9500)
            d = rng.uniform(0.03, 0.16)
            ln = _n(d * 4)
            tt = np.arange(ln) / SR
            tink = np.sin(2 * np.pi * fr * tt) * np.exp(-tt / d) * rng.uniform(0.05, 0.25)
            place(g, pan(tink, rng.uniform(-0.9, 0.9)), rng.exponential(0.22))
        sig += g
    place(buf, norm_peak(reverb_diffuse(sig, rng, rt=0.6, wet=0.15, hi=8000), 0.9), at)
    return buf


def rumble(rng: np.random.Generator, n: int) -> np.ndarray:
    """車両の激しい揺れ：低域ノイズ + ランダムなガタつき"""
    base = fft_filter(stereo_noise(rng, n, 0.8), hi=110) * 2.0
    jolts = crackle(rng, n, 14, 4, lo=80, burst_ms=(25, 90))
    jolts = fft_filter(jolts, hi=600) * 4
    return norm_peak(base + jolts, 0.4)


def debris(rng: np.random.Generator, n: int, at: float, dur: float = 3.5) -> np.ndarray:
    """瓦礫が崩れ落ちて落ち着く音"""
    buf = np.zeros((n, 2))
    L = _n(dur)
    bits = crackle(rng, L, 60, 2, lo=200, burst_ms=(10, 40))
    bits = fft_filter(bits, hi=2500) * 5
    dust = fft_filter(stereo_noise(rng, L, 0.4), lo=300, hi=3000) * env_exp(L, 0.05, 1.0)[:, None] * 0.3
    place(buf, norm_peak(bits + dust, 0.35), at)
    return buf

# ---------------------------------------------------------------- layer renderer


def render_layers(layers: list[dict], duration: float, blast_time: float | None = None,
                  seed: int = 0) -> np.ndarray:
    """episode yaml の sfx リストを1カット分の音声に描画する。
    at: auto の層は blast_time（輝度解析結果）を使う。"""
    n = _n(duration)
    out = np.zeros((n, 2))
    for i, L in enumerate(layers or []):
        rng = np.random.default_rng(seed * 1000 + i)
        typ = L["type"]
        at = L.get("at", 0.0)
        if at == "auto":
            at = blast_time if blast_time is not None else 1.9
        at = float(at) + float(L.get("offset", 0.0))
        gain = float(L.get("gain", 1.0))
        if typ == "blast":
            s = blast(rng, n, at, L.get("space", "street"), float(L.get("size", 1.0)))
        elif typ == "fire_bed":
            s = fire(rng, n)
            if L.get("distant"):
                s = multitap(fft_filter(s, hi=1500), "street") * 0.7
        elif typ == "drone":
            s = drone(rng, n)
        elif typ == "hologram":
            s = hologram(rng, n, at)
        elif typ == "siren":
            s = siren(rng, n, L.get("distant", True))
        elif typ == "car_door":
            s = car_door(rng, n, at, L.get("close", False))
        elif typ == "car_interior":
            s = car_interior(rng, n)
        elif typ == "metal_screech":
            s = metal_screech(rng, n, at, float(L.get("length", 2.8)))
        elif typ == "impact":
            s = impact(rng, n, at, L.get("glass", True))
        elif typ == "rumble":
            s = rumble(rng, n)
        elif typ == "debris":
            s = debris(rng, n, at)
        else:
            raise ValueError(f"unknown sfx type: {typ}")
        if L.get("muffle"):
            if L.get("fade") == "out":
                # 「環境音が遠のく」：時間とともにこもらせる
                x = np.linspace(0, 1, n)[:, None] ** 0.8
                s = s * (1 - x) + fft_filter(s, hi=450) * x
            else:
                s = fft_filter(s, hi=700)
        s = s * fade(n, L.get("fade"))[:, None]
        out += s * gain
    return out
