from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_percentage_error

_METRICS_PATH = Path(__file__).resolve().parent / "metrics.json"

_FREQ_RULE = {"Daily": "D", "Weekly": "W", "Monthly": "MS"}


def _mape_safe(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask = np.abs(y_true) > 1e-9
    if not np.any(mask):
        return float("inf")
    return float(mean_absolute_percentage_error(y_true[mask], y_pred[mask]))


def _lags(s: pd.Series, max_lag: int) -> pd.DataFrame:
    rows = []
    for i in range(max_lag, len(s)):
        row = {f"lag_{k + 1}": float(s.iloc[i - k - 1]) for k in range(max_lag)}
        row["y"] = float(s.iloc[i])
        rows.append(row)
    return pd.DataFrame(rows)


def entrainer_timeseries(
    df: pd.DataFrame,
    date_col: str,
    metric: str,
    frequence: str,
    horizon: int,
) -> tuple[list[dict], dict, pd.Series, pd.DataFrame]:
    if date_col not in df.columns or metric not in df.columns:
        raise ValueError("Colonne date ou métrique invalide.")

    rule = _FREQ_RULE.get(frequence, "MS")
    d = df[[date_col, metric]].copy()
    d[date_col] = pd.to_datetime(d[date_col], errors="coerce")
    d[metric] = pd.to_numeric(d[metric], errors="coerce")
    d = d.dropna()
    if len(d) < 8:
        raise ValueError("Pas assez de points temporels après nettoyage.")

    ts = d.set_index(date_col)[metric].sort_index().resample(rule).mean().dropna()
    if len(ts) < 10:
        raise ValueError("Série agrégée trop courte après resampling.")

    n_test = max(3, int(round(len(ts) * 0.2)))
    train = ts.iloc[:-n_test]
    test = ts.iloc[-n_test:]
    if len(train) < 5:
        raise ValueError("Pas assez de points d'entraînement.")

    results: list[dict] = []

    # Naïf : dernière valeur d'entraînement
    last = float(train.iloc[-1])
    naive_pred = np.full(len(test), last)
    results.append({"modele": "Naif_derniere_valeur", "mape": _mape_safe(test.values, naive_pred)})

    # Tendance linéaire sur l'indice temps
    try:
        X_all = np.arange(len(ts)).reshape(-1, 1)
        X_tr = np.arange(len(train)).reshape(-1, 1)
        lr = LinearRegression()
        lr.fit(X_tr, train.values)
        lin_pred = lr.predict(X_all[-len(test) :])
        results.append({"modele": "Tendance_lineaire", "mape": _mape_safe(test.values, lin_pred)})
    except Exception as e:
        results.append({"modele": "Tendance_lineaire", "mape": float("inf"), "error": str(e)})

    # Random Forest sur retards
    max_lag = max(1, min(5, len(train) // 3))
    lag_df = _lags(train, max_lag)
    if len(lag_df) >= 8:
        Xl = lag_df[[c for c in lag_df.columns if c.startswith("lag_")]]
        yl = lag_df["y"]
        split = int(len(lag_df) * 0.75)
        X_tr, X_te = Xl.iloc[:split], Xl.iloc[split:]
        y_tr, y_te = yl.iloc[:split], yl.iloc[split:]
        for name, est in [
            ("RandomForest_lags", RandomForestRegressor(n_estimators=120, random_state=42)),
            ("GradientBoosting_lags", GradientBoostingRegressor(random_state=42)),
        ]:
            try:
                est.fit(X_tr, y_tr)
                pred = est.predict(X_te)
                results.append({"modele": name, "mape": _mape_safe(y_te.values, pred)})
            except Exception as e:
                results.append({"modele": name, "mape": float("inf"), "error": str(e)})

    valid = [r for r in results if "error" not in r and np.isfinite(r["mape"])]
    if not valid:
        raise RuntimeError("Aucun modèle de série temporelle n'a pu être évalué.")
    best = min(valid, key=lambda r: r["mape"])

    # Prévision simple sur horizon : extrapolation linéaire + complément naïf
    X_full = np.arange(len(ts)).reshape(-1, 1)
    lr_f = LinearRegression()
    lr_f.fit(np.arange(len(train)).reshape(-1, 1), train.values)
    last_date = ts.index[-1]
    future_idx = pd.date_range(last_date, periods=horizon + 1, freq=rule)[1:]
    x_future = np.arange(len(ts), len(ts) + horizon).reshape(-1, 1)
    y_future = lr_f.predict(x_future)
    future_df = pd.DataFrame({"date": future_idx, "prediction": y_future.astype(float)})

    payload = {"gagnant": best, "tous": results}
    _METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    _METRICS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return results, best, ts, future_df
