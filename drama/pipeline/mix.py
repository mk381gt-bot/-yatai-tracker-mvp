"""ミックス：セリフ時のダッキング、ラウドネス合わせ、ルックアヘッド・ピークリミッター"""
from __future__ import annotations

import numpy as np

SR = 48000


def _box(x: np.ndarray, w: int) -> np.ndarray:
    """中心化した移動平均"""
    if w <= 1:
        return x
    c = np.cumsum(np.concatenate([np.zeros(1), np.pad(x, (w // 2, w - w // 2 - 1), mode="edge")]))
    return (c[w:] - c[:-w]) / w


def duck_gain(dialog: np.ndarray, duck_db: float, sr: int = SR) -> np.ndarray:
    """セリフがある区間で SFX バスを下げるゲインカーブ (N,)"""
    env = np.abs(dialog).max(axis=1)
    active = (_box(env, int(0.03 * sr)) > 0.02).astype(float)
    # 前に0.12s・後ろに0.35s広げてから滑らかに
    pre, post = int(0.12 * sr), int(0.35 * sr)
    idx = np.flatnonzero(np.diff(np.concatenate([[0], active, [0]])))
    for s, e in zip(idx[::2], idx[1::2]):
        active[max(0, s - pre):min(len(active), e + post)] = 1
    active = _box(active, int(0.15 * sr))
    floor = 10 ** (duck_db / 20)
    return 1 - (1 - floor) * active


def true_peak_env(x: np.ndarray, os: int = 4) -> np.ndarray:
    """4倍オーバーサンプリングしたサンプル間ピーク（AAC化後の音割れ対策）。(N,)"""
    n = x.shape[0]
    X = np.fft.rfft(x, axis=0)
    up = np.fft.irfft(X, n * os, axis=0) * os
    return np.abs(up).reshape(n, os, -1).max(axis=(1, 2))


def peak_limiter(x: np.ndarray, ceiling_db: float = -0.5, sr: int = SR, look_ms: float = 6) -> np.ndarray:
    """ルックアヘッド・ブリックウォール（ゼロ位相・トゥルーピーク検出）"""
    ceil = 10 ** (ceiling_db / 20)
    peak = np.maximum(np.abs(x).max(axis=1), true_peak_env(x))
    g = np.minimum(1.0, ceil / np.maximum(peak, 1e-9))
    w = max(2, int(look_ms / 1000 * sr))
    n = len(g)
    pad = (-n) % w
    blocks = np.concatenate([g, np.ones(pad)]).reshape(-1, w).min(axis=1)
    nb = np.minimum(blocks, np.minimum(np.concatenate([[1], blocks[:-1]]), np.concatenate([blocks[1:], [1]])))
    gmin = np.repeat(nb, w)[:n]
    gs = _box(gmin, w)
    y = x * gs[:, None]
    return np.clip(y, -ceil, ceil)  # 最終安全クリップ（通常は効かない）


def soft_comp(x: np.ndarray, thresh_db: float = -14, ratio: float = 3.0, sr: int = SR) -> np.ndarray:
    """ゆるいRMSコンプ（爆発と台詞の音量差を少し詰める）"""
    rms = np.sqrt(_box((x ** 2).mean(axis=1), int(0.05 * sr)) + 1e-12)
    lvl = 20 * np.log10(rms)
    over = np.maximum(lvl - thresh_db, 0)
    gain_db = -over * (1 - 1 / ratio)
    g = 10 ** (_box(gain_db, int(0.03 * sr)) / 20)
    return x * g[:, None]


def master(sfx: np.ndarray, dialog: np.ndarray, cfg: dict, end_fade: float = 0.8,
           target_rms_db: float = -17.0) -> np.ndarray:
    sr = cfg.get("sample_rate", SR)
    duck = duck_gain(dialog, cfg.get("dialog_duck_db", -7), sr)
    mix = sfx * duck[:, None] + dialog
    mix = soft_comp(mix, sr=sr)
    # ラウドネス概算：アクティブ区間のRMSを target に合わせる
    e = (mix ** 2).mean(axis=1)
    act = e[e > 1e-6]
    if len(act):
        rms_db = 10 * np.log10(act.mean())
        mix *= 10 ** (np.clip(target_rms_db - rms_db, -12, 18) / 20)
    if end_fade:
        n = int(end_fade * sr)
        mix[-n:] *= np.linspace(1, 0, n)[:, None] ** 2
    # 2回かける：1回目で大きく抑え、2回目で残った僅かな超過を処理
    ceil = cfg.get("limiter_ceiling_db", -0.5)
    return peak_limiter(peak_limiter(mix, ceil, sr), ceil, sr)
