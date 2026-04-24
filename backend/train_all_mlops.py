"""Log the 4 page models to MLflow (classification, clustering, regression, time series)."""
from __future__ import annotations

import os
import socket
from pathlib import Path
from typing import Iterable

import mlflow
import numpy as np

from services.pilotage_dwh import matrice_fournisseurs_features, serie_mensuelle_montant
from services.pilotage_ml import artifact_paths, forecast_six_months, train_all_from_frame


def _port_open(host: str, port: int, timeout: float = 0.35) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _configure_mlflow() -> tuple[str, str]:
    tracking_uri = os.environ.get("MLFLOW_TRACKING_URI")
    if not tracking_uri:
        tracking_uri = "http://127.0.0.1:5001" if _port_open("127.0.0.1", 5001) else "file:./mlruns"

    experiment_name = os.environ.get("MLFLOW_EXPERIMENT_NAME", "ML PI")

    mlflow.set_tracking_uri(tracking_uri)
    try:
        mlflow.set_experiment(experiment_name)
    except Exception as e:
        if tracking_uri.lower().startswith("http"):
            tracking_uri = "file:./mlruns"
            print(f"[!] MLflow server indisponible ({e}) — fallback vers {tracking_uri}")
            mlflow.set_tracking_uri(tracking_uri)
            mlflow.set_experiment(experiment_name)
        else:
            raise

    return tracking_uri, experiment_name


def _safe_mape(actual: Iterable[float], pred: Iterable[float]) -> float | None:
    a = np.asarray(list(actual), dtype=float)
    p = np.asarray(list(pred), dtype=float)
    if a.size == 0 or p.size == 0:
        return None
    a = a[: p.size]
    denom = np.where(np.abs(a) < 1e-8, np.nan, np.abs(a))
    pct = np.abs((a - p[: a.size]) / denom)
    out = float(np.nanmean(pct) * 100.0)
    return out if np.isfinite(out) else None


def _series_values(rows: list[dict]) -> list[float]:
    values: list[float] = []
    for r in rows:
        v = r.get("valeur")
        if v is None:
            continue
        try:
            values.append(float(v))
        except Exception:
            continue
    return values


def train_and_log_all() -> None:
    tracking_uri, experiment_name = _configure_mlflow()
    print(f"MLflow: tracking_uri={tracking_uri} | experiment={experiment_name}", flush=True)
    print("Demarrage du cycle MLOps complet (4 Modeles)...", flush=True)

    df, msg = matrice_fournisseurs_features()
    if df is None or df.empty:
        raise RuntimeError(f"Impossible de charger la matrice fournisseurs: {msg}")

    report = train_all_from_frame(df)
    paths = artifact_paths()

    # 1) Classification
    print("\n--- Entrainement Classification ---", flush=True)
    with mlflow.start_run(run_name="Classification_Diagnostic"):
        mlflow.log_param("model_type", "RandomForestClassifier")
        if msg:
            mlflow.log_param("data_note", msg)
        if report.get("classification"):
            mlflow.log_metric("accuracy_holdout", float(report["classification"].get("accuracy_holdout", 0.0)))
        p = paths.get("classification")
        if p and p.is_file():
            mlflow.log_artifact(str(p))
        print("OK: Classification loggee.", flush=True)

    # 2) Clustering
    print("\n--- Entrainement Clustering ---", flush=True)
    with mlflow.start_run(run_name="Clustering_Positionnement"):
        mlflow.log_param("model_type", "KMeans")
        if report.get("clustering"):
            mlflow.log_metric("k", float(report["clustering"].get("k", 0)))
        p = paths.get("clustering")
        if p and p.is_file():
            mlflow.log_artifact(str(p))
        print("OK: Clustering logge.", flush=True)

    # 3) Regression
    print("\n--- Entrainement Regression ---", flush=True)
    with mlflow.start_run(run_name="Regression_Simulation"):
        mlflow.log_param("model_type", "GradientBoostingRegressor")
        if report.get("regression"):
            mlflow.log_metric("rmse_holdout", float(report["regression"].get("rmse_holdout", 0.0)))
        p = paths.get("regression")
        if p and p.is_file():
            mlflow.log_artifact(str(p))
        print("OK: Regression loggee.", flush=True)

    # 4) Time Series
    print("\n--- Entrainement Time Series ---", flush=True)
    supplier_id = int(df.iloc[0]["id_fournisseur"]) if "id_fournisseur" in df.columns else 1
    rows, err = serie_mensuelle_montant(supplier_id)
    values = _series_values(rows) if rows else []
    if not values:
        base = float(df["montant_total_achat"].mean()) if "montant_total_achat" in df.columns else 10000.0
        values = [max(0.0, base)] * 12
    if len(values) > 6:
        train_vals = values[:-3]
        actual = values[-3:]
    else:
        train_vals = values[:-1] if len(values) > 1 else values
        actual = values[-1:] if values else []
    forecast = forecast_six_months(train_vals)
    mape = _safe_mape(actual, forecast[: len(actual)])

    with mlflow.start_run(run_name="TimeSeries_Alertes"):
        mlflow.log_param("model_type", "ForecastSixMonths")
        mlflow.log_param("supplier_id", int(supplier_id))
        mlflow.log_metric("series_len", float(len(values)))
        if mape is not None:
            mlflow.log_metric("mape", float(mape))
        if err:
            mlflow.log_param("data_note", err)
        print("OK: Time Series loggee.", flush=True)


if __name__ == "__main__":
    train_and_log_all()
    print("\n====================================================")
    print("MLOps Termine. Tous les modeles sont dans MLflow.")
    print("Allez sur http://127.0.0.1:5001 pour comparer !")
    print("====================================================")
