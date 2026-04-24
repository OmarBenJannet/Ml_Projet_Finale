"""
Accès DWH pour l'interface métier « Pilotage Achat » (Sougui_DWH / Sougui_DWH_).
"""
from __future__ import annotations

import functools
import warnings
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import pyodbc

from services.db_connector import dwh_connection_string


def _read_sql(sql: str, con: Any, params: list[Any] | None = None) -> pd.DataFrame:
    """pd.read_sql via pyodbc : pandas émet un UserWarning sur les connecteurs non-SQLAlchemy."""
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message=r"pandas only supports SQLAlchemy connectable.*",
            category=UserWarning,
        )
        if params is not None:
            return pd.read_sql(sql, con, params=params)
        return pd.read_sql(sql, con)

# Colonnes date candidates sur Fact_Achat (première trouvée dans INFORMATION_SCHEMA)
_DATE_CANDIDATES = (
    "date_commande",
    "date_facture",
    "DateCommande",
    "date_achat",
    "Date_Achat",
    "dt_commande",
)


@functools.lru_cache(maxsize=1)
def _fact_achat_date_column() -> str | None:
    try:
        conn = pyodbc.connect(dwh_connection_string(), timeout=8)
    except Exception:
        return None
    try:
        df = _read_sql(
            """
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = N'dbo' AND TABLE_NAME = N'Fact_Achat'
            """,
            conn,
        )
    finally:
        conn.close()
    if df is None or df.empty:
        return None
    lower = {str(r.COLUMN_NAME).lower() for r in df.itertuples(index=False)}
    for cand in _DATE_CANDIDATES:
        if cand.lower() in lower:
            return cand
    return None


def lister_fournisseurs_dropdown(limit: int = 800) -> tuple[list[dict[str, Any]], str | None]:
    """Liste {id_fournisseur, nom_fournisseur} pour les filtres métier."""
    cap = max(1, min(int(limit), 2000))
    sql = f"""
    SELECT DISTINCT TOP ({cap})
        fa.id_fournisseur,
        COALESCE(
            NULLIF(LTRIM(RTRIM(df.nom_fournisseur)), N''),
            N'Fournisseur ' + CAST(fa.id_fournisseur AS NVARCHAR(20))
        ) AS nom_fournisseur
    FROM dbo.Fact_Achat fa
    LEFT JOIN dbo.Dim_Fournisseur df ON fa.id_fournisseur = df.id_fournisseur
    ORDER BY nom_fournisseur
    """
    try:
        conn = pyodbc.connect(dwh_connection_string(), timeout=10)
    except Exception as e:
        return [], str(e)
    try:
        df = _read_sql(sql, conn)
    finally:
        conn.close()
    rows = [
        {"id_fournisseur": int(r.id_fournisseur), "nom_fournisseur": str(r.nom_fournisseur).strip()}
        for r in df.itertuples(index=False)
    ]
    return rows, None


def rechercher_fournisseurs(query: str, limit: int = 20) -> tuple[list[dict[str, Any]], str | None]:
    """Recherche typeahead sur le nom (LIKE), pour barre métier."""
    q = (query or "").strip()
    if len(q) < 2:
        return [], None
    cap = max(1, min(int(limit), 50))
    like = f"%{q}%"
    sql = f"""
    SELECT DISTINCT TOP ({cap})
        fa.id_fournisseur,
        COALESCE(
            NULLIF(LTRIM(RTRIM(df.nom_fournisseur)), N''),
            N'Fournisseur ' + CAST(fa.id_fournisseur AS NVARCHAR(20))
        ) AS nom_fournisseur
    FROM dbo.Fact_Achat fa
    LEFT JOIN dbo.Dim_Fournisseur df ON fa.id_fournisseur = df.id_fournisseur
    WHERE COALESCE(
            NULLIF(LTRIM(RTRIM(df.nom_fournisseur)), N''),
            N'Fournisseur ' + CAST(fa.id_fournisseur AS NVARCHAR(20))
        ) LIKE ?
       OR CAST(fa.id_fournisseur AS NVARCHAR(20)) LIKE ?
    ORDER BY nom_fournisseur
    """
    try:
        conn = pyodbc.connect(dwh_connection_string(), timeout=8)
    except Exception as e:
        return [], str(e)
    try:
        df = _read_sql(sql, conn, params=[like, like])
    finally:
        conn.close()
    rows = [
        {"id_fournisseur": int(r.id_fournisseur), "nom_fournisseur": str(r.nom_fournisseur).strip()}
        for r in df.itertuples(index=False)
    ]
    return rows, None


def _kpi_sql_with_optional_dates(
    supplier_id: int,
    date_debut: str | None,
    date_fin: str | None,
    date_col: str | None,
) -> tuple[str, list[Any]]:
    params: list[Any] = [supplier_id]
    date_filter = ""
    if date_col and (date_debut or date_fin):
        if date_debut:
            date_filter += f" AND CAST(fa.[{date_col.replace(']', ']]')}] AS DATE) >= ?"
            params.append(date_debut)
        if date_fin:
            date_filter += f" AND CAST(fa.[{date_col.replace(']', ']]')}] AS DATE) <= ?"
            params.append(date_fin)
    sql = f"""
    SELECT
        CAST(COUNT(*) AS FLOAT) AS frequence_commandes,
        CAST(COALESCE(SUM(fa.montant_ht_facture), 0) AS FLOAT) AS montant_total_achat,
        CAST(COALESCE(AVG(fa.montant_ht_facture), 0) AS FLOAT) AS panier_moyen
    FROM dbo.Fact_Achat fa
    WHERE fa.id_fournisseur = ?{date_filter}
    """
    return sql, params


def charger_contexte_fournisseur(
    supplier_id: int,
    date_debut: str | None = None,
    date_fin: str | None = None,
) -> dict[str, Any]:
    """
    KPI + champs métier dérivés pour pré-remplissage UI.
    Retourne volume_achat, impact_production (1-10), score_dependance (1-10),
    frequence, panier, defaults régression / série.
    """
    dcol = _fact_achat_date_column()
    try:
        conn = pyodbc.connect(dwh_connection_string(), timeout=12)
    except Exception as e:
        return _contexte_fallback_demo(supplier_id, str(e))

    try:
        sql, params = _kpi_sql_with_optional_dates(supplier_id, date_debut, date_fin, dcol)
        kpi = _read_sql(sql, conn, params=params)
        if kpi.empty or float(kpi.iloc[0]["frequence_commandes"] or 0) == 0:
            sql0, p0 = _kpi_sql_with_optional_dates(supplier_id, None, None, None)
            kpi = _read_sql(sql0, conn, params=p0)

        ref = _read_sql(
            """
            SELECT
                fa.id_fournisseur,
                CAST(SUM(fa.montant_ht_facture) AS FLOAT) AS montant_total_achat,
                CAST(COUNT(*) AS FLOAT) AS frequence_commandes
            FROM dbo.Fact_Achat fa
            GROUP BY fa.id_fournisseur
            """,
            conn,
        )
    except Exception as e:
        return _contexte_fallback_demo(supplier_id, str(e))
    finally:
        conn.close()

    row = kpi.iloc[0]
    montant = float(row["montant_total_achat"] or 0)
    freq = float(row["frequence_commandes"] or 0)
    panier = float(row["panier_moyen"] or 0)

    if ref is not None and len(ref) > 1:
        p90_m = float(np.percentile(ref["montant_total_achat"].dropna(), 90))
        p90_f = float(np.percentile(ref["frequence_commandes"].dropna(), 90))
        p90_m = max(p90_m, 1.0)
        p90_f = max(p90_f, 1.0)
    else:
        p90_m = max(montant, 1.0)
        p90_f = max(freq, 1.0)

    impact = int(np.clip(1 + round(9 * min(1.0, freq / p90_f)), 1, 10))
    dependance = int(np.clip(1 + round(9 * min(1.0, montant / p90_m)), 1, 10))

    return {
        "ok": True,
        "db_error": None,
        "id_fournisseur": supplier_id,
        "volume_achat": round(montant, 2),
        "impact_production": impact,
        "score_dependance": dependance,
        "frequence_commandes": int(freq),
        "panier_moyen": round(panier, 2),
        "quantites_prevues_default": max(1, int(round(freq))),
        "delai_paiement_default": 45,
        "has_date_column": dcol is not None,
        "date_column": dcol,
    }


def _contexte_fallback_demo(supplier_id: int, err: str | None) -> dict[str, Any]:
    rng = np.random.RandomState(supplier_id % 997)
    montant = float(rng.uniform(25_000, 220_000))
    freq = int(rng.poisson(18) + 1)
    return {
        "ok": False,
        "db_error": err or "Données de démonstration (base indisponible).",
        "id_fournisseur": supplier_id,
        "volume_achat": round(montant, 2),
        "impact_production": int(rng.randint(3, 9)),
        "score_dependance": int(rng.randint(3, 9)),
        "frequence_commandes": freq,
        "panier_moyen": round(montant / max(freq, 1), 2),
        "quantites_prevues_default": freq,
        "delai_paiement_default": 45,
        "has_date_column": False,
        "date_column": None,
    }


def serie_mensuelle_volume(supplier_id: int, mois_historique: int = 24) -> tuple[list[dict[str, Any]], str | None]:
    """Série agrégée (nombre de lignes Fact_Achat par mois) pour graphique flux."""
    dcol = _fact_achat_date_column()
    if not dcol:
        ctx = charger_contexte_fournisseur(supplier_id)
        total = ctx.get("frequence_commandes", 12)
        synth = []
        rng = np.random.RandomState(42)
        base = max(1, int(total) // 12)
        for i in range(12):
            synth.append(
                {
                    "periode": f"H{i+1:02d}",
                    "valeur": float(max(0, rng.poisson(base) + base // 2)),
                    "synthetic": True,
                }
            )
        return synth, "Colonne date absente — série illustrative."

    safe_col = dcol.replace("]", "]]")
    sql = f"""
    SELECT
        LEFT(CONVERT(VARCHAR(10), CAST(fa.[{safe_col}] AS DATE), 7) AS periode,
        CAST(COUNT(*) AS FLOAT) AS valeur
    FROM dbo.Fact_Achat fa
    WHERE fa.id_fournisseur = ?
      AND fa.[{safe_col}] IS NOT NULL
      AND CAST(fa.[{safe_col}] AS DATE) >= DATEADD(MONTH, ?, GETDATE())
    GROUP BY LEFT(CONVERT(VARCHAR(10), CAST(fa.[{safe_col}] AS DATE), 7)
    ORDER BY periode
    """
    try:
        conn = pyodbc.connect(dwh_connection_string(), timeout=15)
    except Exception as e:
        return [], str(e)
    try:
        df = _read_sql(sql, conn, params=[supplier_id, -int(mois_historique)])
    finally:
        conn.close()
    if df is None or df.empty:
        return [], None
    out = [
        {"periode": str(r.periode), "valeur": float(r.valeur), "synthetic": False}
        for r in df.itertuples(index=False)
    ]
    return out, None


def serie_mensuelle_montant(supplier_id: int, mois_historique: int = 18) -> tuple[list[dict[str, Any]], str | None]:
    """Montant HT facturé par mois (pour graphique coûts / historique)."""
    dcol = _fact_achat_date_column()
    if not dcol:
        ctx = charger_contexte_fournisseur(supplier_id)
        total = float(ctx.get("volume_achat") or 100_000)
        rng = np.random.RandomState(99)
        synth = []
        base = max(1000, total / 12)
        for i in range(12):
            synth.append(
                {
                    "periode": f"H{i+1:02d}",
                    "valeur": float(max(500, rng.normal(base, base * 0.15))),
                    "synthetic": True,
                }
            )
        return synth, "Colonne date absente — série illustrative."

    safe_col = dcol.replace("]", "]]")
    sql = f"""
    SELECT
        LEFT(CONVERT(VARCHAR(10), CAST(fa.[{safe_col}] AS DATE), 7) AS periode,
        CAST(SUM(fa.montant_ht_facture) AS FLOAT) AS valeur
    FROM dbo.Fact_Achat fa
    WHERE fa.id_fournisseur = ?
      AND fa.[{safe_col}] IS NOT NULL
      AND CAST(fa.[{safe_col}] AS DATE) >= DATEADD(MONTH, ?, GETDATE())
    GROUP BY LEFT(CONVERT(VARCHAR(10), CAST(fa.[{safe_col}] AS DATE), 7)
    ORDER BY periode
    """
    try:
        conn = pyodbc.connect(dwh_connection_string(), timeout=15)
    except Exception as e:
        return [], str(e)
    try:
        df = _read_sql(sql, conn, params=[supplier_id, -int(mois_historique)])
    finally:
        conn.close()
    if df is None or df.empty:
        return [], None
    out = [
        {"periode": str(r.periode), "valeur": float(r.valeur), "synthetic": False}
        for r in df.itertuples(index=False)
    ]
    return out, None


def matrice_fournisseurs_features() -> tuple[pd.DataFrame | None, str | None]:
    """Une ligne par fournisseur pour clustering / entraînement."""
    sql = """
    SELECT
        fa.id_fournisseur,
        COALESCE(
            NULLIF(LTRIM(RTRIM(df.nom_fournisseur)), N''),
            N'Fournisseur ' + CAST(fa.id_fournisseur AS NVARCHAR(20))
        ) AS nom_fournisseur,
        CAST(COUNT(*) AS FLOAT) AS frequence_commandes,
        CAST(SUM(fa.montant_ht_facture) AS FLOAT) AS montant_total_achat,
        CAST(AVG(fa.montant_ht_facture) AS FLOAT) AS panier_moyen
    FROM dbo.Fact_Achat fa
    LEFT JOIN dbo.Dim_Fournisseur df ON fa.id_fournisseur = df.id_fournisseur
    GROUP BY fa.id_fournisseur, df.nom_fournisseur
    HAVING COUNT(*) >= 1
    """
    try:
        conn = pyodbc.connect(dwh_connection_string(), timeout=15)
    except Exception as e:
        return None, str(e)
    try:
        df = _read_sql(sql, conn)
    finally:
        conn.close()
    if df is None or len(df) < 4:
        return _matrice_synthetic(), "Peu de fournisseurs en base — matrice de démo."
    return df, None


def _matrice_synthetic() -> pd.DataFrame:
    rng = np.random.RandomState(7)
    n = 40
    return pd.DataFrame(
        {
            "id_fournisseur": np.arange(1, n + 1),
            "nom_fournisseur": [f"Fournisseur {i}" for i in range(1, n + 1)],
            "frequence_commandes": rng.poisson(15, n).astype(float) + 1,
            "montant_total_achat": rng.uniform(8_000, 200_000, n),
            "panier_moyen": rng.uniform(400, 4_000, n),
        }
    )


def aujourd_hui_iso() -> str:
    return date.today().isoformat()
