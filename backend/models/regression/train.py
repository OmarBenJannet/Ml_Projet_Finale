from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

_METRICS_PATH = Path(__file__).resolve().parent / "metrics.json"


def _build_preprocess(X: pd.DataFrame) -> ColumnTransformer:
    num_cols = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    cat_cols = [c for c in X.columns if c not in num_cols]
    transformers = []
    if num_cols:
        transformers.append(("num", StandardScaler(), num_cols))
    if cat_cols:
        transformers.append(
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols)
        )
    if not transformers:
        raise ValueError("Aucune colonne utilisable pour la régression.")
    return ColumnTransformer(transformers)


def entrainer_regression(
    df: pd.DataFrame,
    target: str,
    features: list[str],
) -> tuple[list[dict], dict]:
    if target not in df.columns:
        raise ValueError(f"Colonne cible absente : {target}")
    use_cols = [c for c in features if c in df.columns and c != target]
    if not use_cols:
        raise ValueError("Sélectionnez au moins une variable prédictive.")

    work = df[use_cols + [target]].dropna()
    if len(work) < 8:
        raise ValueError("Pas assez de lignes complètes pour entraîner (minimum 8).")

    X = work[use_cols]
    y = work[target].astype(float)
    preprocessor = _build_preprocess(X)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42
    )

    candidates: list[tuple[str, object]] = [
        ("LinearRegression", LinearRegression()),
        ("RandomForest", RandomForestRegressor(n_estimators=120, random_state=42)),
        ("GradientBoosting", GradientBoostingRegressor(random_state=42)),
    ]
    try:
        from xgboost import XGBRegressor

        candidates.append(
            (
                "XGBoost",
                XGBRegressor(
                    n_estimators=120,
                    max_depth=5,
                    learning_rate=0.1,
                    random_state=42,
                ),
            )
        )
    except Exception:
        pass

    results: list[dict] = []
    for name, est in candidates:
        try:
            pipe = Pipeline([("prep", preprocessor), ("reg", est)])
            pipe.fit(X_train, y_train)
            pred = pipe.predict(X_test)
            results.append(
                {
                    "modele": name,
                    "r2": float(r2_score(y_test, pred)),
                    "mae": float(mean_absolute_error(y_test, pred)),
                }
            )
        except Exception as e:
            results.append({"modele": name, "r2": float("-inf"), "mae": float("inf"), "error": str(e)})

    valid = [r for r in results if "error" not in r]
    if not valid:
        raise RuntimeError("Aucun modèle n'a pu être entraîné.")
    best = max(valid, key=lambda r: r["r2"])
    payload = {"gagnant": best, "tous": results}
    _METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    _METRICS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return results, best
