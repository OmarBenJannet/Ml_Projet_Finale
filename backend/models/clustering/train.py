from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import calinski_harabasz_score, silhouette_score
from sklearn.preprocessing import StandardScaler

_METRICS_PATH = Path(__file__).resolve().parent / "metrics.json"


def entrainer_clustering(
    df: pd.DataFrame,
    features: list[str],
    n_clusters: int,
    eps: float,
) -> tuple[list[dict], dict, pd.DataFrame]:
    cols = [c for c in features if c in df.columns]
    if len(cols) < 2:
        raise ValueError("Au moins deux variables numériques sont nécessaires.")

    X = df[cols].apply(pd.to_numeric, errors="coerce").dropna()
    if len(X) < 10:
        raise ValueError("Pas assez de lignes numériques valides pour le clustering.")

    Xs = StandardScaler().fit_transform(X.values)
    results: list[dict] = []
    labels_by_model: dict[str, np.ndarray] = {}

    def _add(name: str, labels: np.ndarray) -> None:
        uniq = np.unique(labels[labels >= 0]) if name == "DBSCAN" else np.unique(labels)
        n_lab = len(uniq)
        if n_lab < 2 or (name == "DBSCAN" and n_lab < 2):
            results.append({"modele": name, "silhouette": 0.0, "note": "clusters_insuffisants"})
            return
        try:
            sil = float(silhouette_score(Xs, labels))
            ch = float(calinski_harabasz_score(Xs, labels))
        except Exception:
            sil, ch = 0.0, 0.0
        results.append({"modele": name, "silhouette": sil, "calinski_harabasz": ch})
        labels_by_model[name] = labels

    k = max(2, min(n_clusters, len(X) - 1))
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    _add("KMeans", km.fit_predict(Xs))

    db = DBSCAN(eps=eps, min_samples=max(3, min(5, len(X) // 10)))
    _add("DBSCAN", db.fit_predict(Xs))

    ac = AgglomerativeClustering(n_clusters=k)
    _add("Agglomerative", ac.fit_predict(Xs))

    valid = [r for r in results if "silhouette" in r and r.get("silhouette", 0) > 0]
    pool = valid if valid else [r for r in results if "silhouette" in r]
    if not pool:
        raise RuntimeError("Impossible de scorer le clustering.")
    best = max(pool, key=lambda r: r["silhouette"])
    best_name = best["modele"]
    labels = labels_by_model.get(best_name)
    if labels is None:
        labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(Xs)
        best_name = "KMeans"

    pca = PCA(n_components=2, random_state=42)
    xy = pca.fit_transform(Xs)
    viz = pd.DataFrame(
        {
            "pc1": xy[:, 0],
            "pc2": xy[:, 1],
            "cluster": labels.astype(int),
        },
        index=X.index[: len(xy)],
    )

    gagnant = {"modele": best_name, "silhouette": best["silhouette"]}
    payload = {"gagnant": gagnant, "tous": results}
    _METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    _METRICS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return results, gagnant, viz.reset_index(drop=True)
