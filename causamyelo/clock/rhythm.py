from __future__ import annotations
import numpy as np
import pandas as pd


def harmonic_design(time_h: np.ndarray | pd.Series, periods: tuple[float, ...] = (12.0, 24.0)) -> np.ndarray:
    t = np.asarray(time_h, dtype=float)
    cols = [np.ones_like(t)]
    for p in periods:
        omega = 2.0 * np.pi / p
        cols.extend([np.cos(omega * t), np.sin(omega * t)])
    return np.column_stack(cols)


def decompose_series(time_h, values, periods: tuple[float, ...] = (12.0, 24.0)) -> dict:
    t = np.asarray(time_h, dtype=float)
    y = np.asarray(values, dtype=float)
    mask = np.isfinite(t) & np.isfinite(y)
    t, y = t[mask], y[mask]
    if len(y) < 2 * len(periods) + 2:
        return {"n": int(len(y)), "mesor": np.nan, **{f"amp_{int(p)}h": np.nan for p in periods}, **{f"phase_{int(p)}h": np.nan for p in periods}}
    X = harmonic_design(t, periods)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ beta
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    out = {"n": int(len(y)), "mesor": float(beta[0]), "harmonic_r2": float(1 - ss_res / ss_tot) if ss_tot > 1e-12 else 0.0}
    k = 1
    for p in periods:
        c, s = float(beta[k]), float(beta[k + 1]); k += 2
        amp = float(np.sqrt(c * c + s * s))
        omega = 2.0 * np.pi / p
        phase_rad = float(np.arctan2(s, c))
        phase_h = float((phase_rad / omega) % p)
        out[f"amp_{int(p)}h"] = amp
        out[f"phase_{int(p)}h"] = phase_h
    return out


def decompose_table(df: pd.DataFrame, features: list[str], group_cols: list[str] | None = None, time_col: str = "time_h") -> pd.DataFrame:
    group_cols = group_cols or ["condition"]
    rows = []
    for keys, g in df.groupby(group_cols, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        base = dict(zip(group_cols, keys))
        for feature in features:
            if feature not in g.columns:
                continue
            rows.append({**base, "feature": feature, **decompose_series(g[time_col], g[feature])})
    return pd.DataFrame(rows)
