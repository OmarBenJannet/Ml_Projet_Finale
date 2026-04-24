"""
Modèles pré-entraînés « Pilotage Achat » (classification proba, régression, série, clustering).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

BASE = Path(__file__).resolve().parent.parent
ARTIFACT_DIR = BASE / "artifacts" / "pilotage"

CLS_NAME = "classification.joblib"
REG_NAME = "regression.joblib"
CLUST_NAME = "clustering.joblib"


def _ensure_dir() -> None:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


def artifact_paths() -> dict[str, Path]:
    return {
        "classification": ARTIFACT_DIR / CLS_NAME,
        "regression": ARTIFACT_DIR / REG_NAME,
        "clustering": ARTIFACT_DIR / CLUST_NAME,
    }


def train_all_from_frame(df: pd.DataFrame) -> dict[str, Any]:
    """Entraîne les 3 bundles à partir d'un DataFrame fournisseurs (agrégats)."""
    _ensure_dir()
    report: dict[str, Any] = {}
    d = df.copy()
    d = d.dropna(subset=["montant_total_achat", "frequence_commandes", "panier_moyen"])
    if len(d) < 6:
        raise ValueError("Pas assez de fournisseurs pour entraîner.")

    # --- Référence percentiles (même logique que pilotage_dwh)
    p90_m = float(np.percentile(d["montant_total_achat"], 90))
    p90_f = float(np.percentile(d["frequence_commandes"], 90))
    p90_m = max(p90_m, 1.0)
    p90_f = max(p90_f, 1.0)

    def _impact(freq: float) -> int:
        return int(np.clip(1 + round(9 * min(1.0, freq / p90_f)), 1, 10))

    def _dep(montant: float) -> int:
        return int(np.clip(1 + round(9 * min(1.0, montant / p90_m)), 1, 10))

    d["impact_production"] = d["frequence_commandes"].map(_impact)
    d["score_dependance"] = d["montant_total_achat"].map(_dep)
    d["strategique"] = (d["montant_total_achat"] > d["montant_total_achat"].median()).astype(int)

    Xc = d[["montant_total_achat", "impact_production", "score_dependance"]].astype(float)
    yc = d["strategique"]
    strat = yc if yc.nunique() > 1 else None
    Xc_train, Xc_test, yc_train, yc_test = train_test_split(
        Xc, yc, test_size=0.25, random_state=42, stratify=strat
    )
    sc_c = StandardScaler()
    Xcs = sc_c.fit_transform(Xc_train)
    clf = RandomForestClassifier(n_estimators=120, random_state=42, max_depth=8)
    clf.fit(Xcs, yc_train)
    acc = float(clf.score(sc_c.transform(Xc_test), yc_test))
    joblib.dump(
        {
            "scaler": sc_c,
            "model": clf,
            "feature_names": ["volume_achat", "impact_production", "score_dependance"],
            "acc_val": acc,
        },
        ARTIFACT_DIR / CLS_NAME,
    )
    report["classification"] = {"accuracy_holdout": round(acc, 4)}

    rng = np.random.RandomState(42)
    delai = rng.normal(45, 12, len(d))
    delai = np.clip(delai, 15, 90)
    Xr = np.column_stack([d["frequence_commandes"].values, delai, d["panier_moyen"].values])
    yr = d["montant_total_achat"].values.astype(float)
    Xr_train, Xr_test, yr_train, yr_test = train_test_split(Xr, yr, test_size=0.25, random_state=42)
    sc_r = StandardScaler()
    reg = GradientBoostingRegressor(random_state=42, max_depth=4, n_estimators=100)
    reg.fit(sc_r.fit_transform(Xr_train), yr_train)
    pred_t = reg.predict(sc_r.transform(Xr_test))
    rmse = float(math.sqrt(mean_squared_error(yr_test, pred_t)))
    joblib.dump(
        {
            "scaler": sc_r,
            "model": reg,
            "feature_names": ["quantites_prevues", "delai_paiement", "panier_moyen"],
            "rmse": rmse,
        },
        ARTIFACT_DIR / REG_NAME,
    )
    report["regression"] = {"rmse_holdout": round(rmse, 2)}

    Xk = d[["montant_total_achat", "frequence_commandes", "panier_moyen"]].astype(float)
    sc_k = StandardScaler()
    Xks = sc_k.fit_transform(Xk)
    k = min(4, max(2, len(d) // 5))
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = km.fit_predict(Xks)
    pca = PCA(n_components=2, random_state=42)
    xy = pca.fit_transform(Xks)
    centroids_montant: list[float] = []
    for c in range(k):
        mask = labels == c
        centroids_montant.append(float(d.loc[mask, "montant_total_achat"].mean()))
    order = np.argsort(np.array(centroids_montant))[::-1]
    rank_labels = [
        "Partenaires Stratégiques (Gros Volume)",
        "Fournisseurs Importants",
        "Fournisseurs Réguliers (Flux Principal)",
        "Fournisseurs Secondaires (Petit Volume)",
    ]
    cluster_titles = [f"Segment {i}" for i in range(k)]
    for rank, cluster_id in enumerate(order):
        cluster_titles[int(cluster_id)] = rank_labels[min(rank, len(rank_labels) - 1)]

    joblib.dump(
        {
            "scaler": sc_k,
            "kmeans": km,
            "pca": pca,
            "feature_names": ["montant_total_achat", "frequence_commandes", "panier_moyen"],
            "cluster_titles": cluster_titles,
        },
        ARTIFACT_DIR / CLUST_NAME,
    )
    report["clustering"] = {"k": k, "silhouette_note": "entraîné"}

    meta_path = ARTIFACT_DIR / "training_report.json"
    meta_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def load_classification() -> dict[str, Any] | None:
    p = ARTIFACT_DIR / CLS_NAME
    if not p.is_file():
        return None
    return joblib.load(p)


def load_regression() -> dict[str, Any] | None:
    p = ARTIFACT_DIR / REG_NAME
    if not p.is_file():
        return None
    return joblib.load(p)


def load_clustering() -> dict[str, Any] | None:
    p = ARTIFACT_DIR / CLUST_NAME
    if not p.is_file():
        return None
    return joblib.load(p)


def predict_classification(volume: float, impact: int, dependance: int) -> dict[str, Any]:
    b = load_classification()
    if not b:
        return {"ok": False, "error": "Modèle classification absent — lancez train_pilotage_models.py"}
    X = np.array([[float(volume), float(impact), float(dependance)]], dtype=float)
    Xs = b["scaler"].transform(X)
    clf: RandomForestClassifier = b["model"]
    proba = clf.predict_proba(Xs)[0]
    # classe 0 = Standard, 1 = Stratégique (convention entraînement)
    p_std = float(proba[0])
    p_strat = float(proba[1]) if len(proba) > 1 else 1.0 - p_std
    pred = int(clf.predict(Xs)[0])
    stratégique = pred == 1
    if stratégique:
        reco = (
            "Fournisseur potentiellement stratégique : renforcer le dialogue contractuel, "
            "anticiper les négociations et prévoir un plan de secours (double sourcing, stocks tampon)."
        )
        short = "Plan de secours & suivi renforcé recommandés."
    else:
        reco = (
            "Profil plutôt standard : maintenir un suivi annuel, automatiser le pilotage "
            "et réserver les audits approfondis aux évolutions de volume ou de risque."
        )
        short = "Suivi de routine — révision périodique suffisante."
    return {
        "ok": True,
        "label": "STRATÉGIQUE" if stratégique else "STANDARD",
        "strategique": stratégique,
        "proba_standard_pct": round(100 * p_std, 1),
        "proba_strategique_pct": round(100 * p_strat, 1),
        "recommandation": reco,
        "recommandation_courte": short,
    }


def predict_regression(quantites: float, delai: float, panier: float) -> dict[str, Any]:
    b = load_regression()
    if not b:
        return {"ok": False, "error": "Modèle régression absent — lancez train_pilotage_models.py"}
    X = np.array([[float(quantites), float(delai), float(panier)]], dtype=float)
    pred = float(b["model"].predict(b["scaler"].transform(X))[0])
    rmse = float(b.get("rmse") or max(pred * 0.12, 500))
    return {
        "ok": True,
        "montant_predit": round(pred, 2),
        "ic_bas": round(max(0, pred - 1.96 * rmse), 2),
        "ic_haut": round(pred + 1.96 * rmse, 2),
        "rmse": round(rmse, 2),
    }


def forecast_six_months(values: list[float]) -> list[float]:
    """Prévision simple sur 6 mois (tendance linéaire + lissage)."""
    v = [float(x) for x in values if x is not None and not (isinstance(x, float) and math.isnan(x))]
    h = 6
    if len(v) < 2:
        base = v[-1] if v else 0.0
        return [max(0.0, base)] * h
    y = np.array(v, dtype=float)
    x = np.arange(len(y))
    slope, intercept = np.polyfit(x, y, 1)
    last = y[-1]
    out = []
    for m in range(1, h + 1):
        raw = intercept + slope * (len(y) - 1 + m)
        # ne pas décoller brutalement : mélange tendance et dernier niveau
        blended = 0.55 * raw + 0.45 * last
        out.append(float(max(0.0, blended)))
    return out


def build_cluster_chart_payload(df: pd.DataFrame, supplier_id: int) -> dict[str, Any]:
    b = load_clustering()
    if b is None or df is None or df.empty:
        return {"ok": False, "error": "Modèle clustering ou données absents."}
    cols = b["feature_names"]
    d = df.copy()
    # On remplace les données manquantes par 0 au lieu de supprimer les lignes
    for col in cols:
        if col in d.columns:
            d[col] = d[col].fillna(0)
            
    if len(d) < 2:
        return {"ok": False, "error": "Pas assez de points pour la carte."}
    X = d[cols].astype(float).values
    Xs = b["scaler"].transform(X)
    labels = b["kmeans"].predict(Xs)
    xy = b["pca"].transform(Xs)
    titles = b.get("cluster_titles") or [f"Segment {i}" for i in range(int(labels.max()) + 1)]

    palette = ["#38bdf8", "#fbbf24", "#a78bfa", "#f472b6", "#34d399", "#fb923c"]
    points = []
    for i in range(len(d)):
        row = d.iloc[i]
        rid = int(row["id_fournisseur"])
        nom = str(row["nom_fournisseur"]) if "nom_fournisseur" in row.index and pd.notna(row["nom_fournisseur"]) else f"#{rid}"
        c = int(labels[i])
        points.append(
            {
                "x": round(float(xy[i, 0]), 4),
                "y": round(float(xy[i, 1]), 4),
                "id": rid,
                "nom": nom[:40],
                "cluster": c,
                "segment": titles[c] if c < len(titles) else f"Segment {c}",
                "highlight": rid == int(supplier_id),
                "color": palette[c % len(palette)],
            }
        )
    return {"ok": True, "points": points}
