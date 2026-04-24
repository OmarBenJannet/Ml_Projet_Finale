"""
Sougui_DWH : catalogue fournisseurs (Fact_Achat + Dim_Fournisseur) + KPI par id_fournisseur.
"""
import os
from typing import Any

SERVER = os.environ.get("SQL_SERVER", r"DESKTOP-G68V9AE\OMAR")
DATABASE = os.environ.get("SQL_DATABASE", "Sougui_DWH")


def _conn_str() -> str:
    return (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;"
    )


def _rows_fournisseurs(limit: int) -> list[dict[str, Any]]:
    import pandas as pd
    import pyodbc

    cap = max(1, min(int(limit), 500))
    sql = f"""
    SELECT DISTINCT TOP ({cap}) fa.id_fournisseur,
        COALESCE(
            NULLIF(LTRIM(RTRIM(df.nom_fournisseur)), ''),
            N'Fournisseur ' + CAST(fa.id_fournisseur AS NVARCHAR(20))
        ) AS nom_fournisseur
    FROM Fact_Achat fa
    LEFT JOIN Dim_Fournisseur df ON fa.id_fournisseur = df.id_fournisseur
    ORDER BY nom_fournisseur
    """
    conn = pyodbc.connect(_conn_str(), timeout=8)
    try:
        df = pd.read_sql(sql, conn)
    finally:
        conn.close()
    return [
        {"id": int(r["id_fournisseur"]), "nom": str(r["nom_fournisseur"]).strip()}
        for _, r in df.iterrows()
    ]


def _rows_fournisseurs_fallback(limit: int) -> list[dict[str, Any]]:
    import pandas as pd
    import pyodbc

    cap = max(1, min(int(limit), 500))
    sql = f"""
    SELECT DISTINCT TOP ({cap}) id_fournisseur,
        N'Fournisseur ' + CAST(id_fournisseur AS NVARCHAR(20)) AS nom_fournisseur
    FROM Fact_Achat
    ORDER BY id_fournisseur
    """
    conn = pyodbc.connect(_conn_str(), timeout=8)
    try:
        df = pd.read_sql(sql, conn)
    finally:
        conn.close()
    return [
        {"id": int(r["id_fournisseur"]), "nom": str(r["nom_fournisseur"]).strip()}
        for _, r in df.iterrows()
    ]


def catalog_fournisseurs(limit: int = 500) -> tuple[list[dict[str, Any]], str | None]:
    """Liste complète pour le menu déroulant. (liste, erreur si échec total)."""
    try:
        return _rows_fournisseurs(limit), None
    except Exception:
        try:
            return _rows_fournisseurs_fallback(limit), None
        except Exception as e:
            return [], str(e)


def suggestions_indicateurs_par_fournisseur(max_each: int = 35) -> dict[str, list[str]]:
    """
    Valeurs observées dans la base (agrégées par fournisseur) pour alimenter les <datalist>.
    """
    import pandas as pd
    import pyodbc

    cap = max(5, min(int(max_each), 60))
    conn = pyodbc.connect(_conn_str(), timeout=8)
    try:
        q_nb = f"SELECT DISTINCT TOP ({cap}) nb_achats AS v FROM (SELECT COUNT(*) AS nb_achats FROM Fact_Achat GROUP BY id_fournisseur) t ORDER BY nb_achats"
        q_td = f"SELECT DISTINCT TOP ({cap}) total_depense AS v FROM (SELECT SUM(montant_ht_facture) AS total_depense FROM Fact_Achat GROUP BY id_fournisseur) t ORDER BY total_depense"
        q_pm = f"SELECT DISTINCT TOP ({cap}) panier_moyen AS v FROM (SELECT AVG(montant_ht_facture) AS panier_moyen FROM Fact_Achat GROUP BY id_fournisseur) t ORDER BY panier_moyen"
        nb = pd.read_sql(q_nb, conn)["v"].dropna().tolist()
        td = pd.read_sql(q_td, conn)["v"].dropna().tolist()
        pm = pd.read_sql(q_pm, conn)["v"].dropna().tolist()
    finally:
        conn.close()

    def fmt_int(x):
        return str(int(round(float(x))))

    def fmt_dec(x):
        return f"{float(x):.2f}"

    return {
        "nb": [fmt_int(x) for x in nb],
        "td": [fmt_dec(x) for x in td],
        "pm": [fmt_dec(x) for x in pm],
    }


def suggestions_indicateurs_safe() -> dict[str, list[str]]:
    try:
        return suggestions_indicateurs_par_fournisseur()
    except Exception:
        return {"nb": [], "td": [], "pm": []}


def get_kpis_fournisseur(supplier_id: int) -> dict[str, float] | None:
    import pandas as pd
    import pyodbc

    sql = """
    SELECT
        COUNT(*) AS Nb_Achats,
        SUM(montant_ht_facture) AS Total_Depense,
        AVG(montant_ht_facture) AS Panier_Moyen
    FROM Fact_Achat
    WHERE id_fournisseur = ?
    GROUP BY id_fournisseur
    """
    conn = pyodbc.connect(_conn_str(), timeout=8)
    try:
        df = pd.read_sql(sql, conn, params=[supplier_id])
    finally:
        conn.close()
    if df is None or df.empty:
        return None
    row = df.iloc[0]
    return {
        "Nb_Achats": float(row["Nb_Achats"]),
        "Total_Depense": float(row["Total_Depense"]),
        "Panier_Moyen": float(row["Panier_Moyen"]),
    }
