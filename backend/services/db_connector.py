from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import pandas as pd
import pyodbc

_SERVER = os.environ.get("SQL_SERVER", r"DESKTOP-G68V9AE\OMAR")
# Ex. Sougui_DWH ou Sougui_DWH_ selon l'instance
_DATABASE = os.environ.get("SQL_DATABASE", "Sougui_DWH")


def dwh_connection_string() -> str:
    """Chaîne ODBC partagée (Sougui_DWH / Sougui_DWH_, etc.)."""
    return _conn_str()


def _conn_str() -> str:
    return (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={_SERVER};DATABASE={_DATABASE};Trusted_Connection=yes;"
    )


def _quote_ident(name: str) -> str:
    if not name or not re.match(r"^[\w]+$", name, re.UNICODE):
        raise ValueError(f"Identifiant SQL invalide : {name!r}")
    return f"[{name.replace(']', ']]')}]"


def lister_tables() -> pd.DataFrame:
    sql = """
    SELECT TABLE_SCHEMA, TABLE_NAME
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_TYPE = N'BASE TABLE'
    ORDER BY TABLE_SCHEMA, TABLE_NAME
    """
    conn = pyodbc.connect(_conn_str(), timeout=8)
    try:
        return pd.read_sql(sql, conn)
    finally:
        conn.close()


def lister_colonnes(schema: str, table: str) -> pd.DataFrame:
    conn = pyodbc.connect(_conn_str(), timeout=8)
    try:
        return pd.read_sql(
            """
            SELECT COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
            ORDER BY ORDINAL_POSITION
            """,
            conn,
            params=[schema, table],
        )
    finally:
        conn.close()


def charger_table_qualifiee(schema: str, table: str, limit: int = 10_000) -> pd.DataFrame:
    cap = max(1, min(int(limit), 500_000))
    fq = f"{_quote_ident(schema)}.{_quote_ident(table)}"
    sql = f"SELECT TOP ({cap}) * FROM {fq}"
    conn = pyodbc.connect(_conn_str(), timeout=30)
    try:
        return pd.read_sql(sql, conn)
    finally:
        conn.close()


def charger_table_filtree(
    schema: str,
    table: str,
    limit: int,
    filter_col: str | None = None,
    min_value: float | None = None,
    max_value: float | None = None,
    date_col: str | None = None,
    date_min: str | None = None,
    date_max: str | None = None,
    cat_col: str | None = None,
    cat_value: str | None = None,
) -> pd.DataFrame:
    cap = max(1, min(int(limit), 500_000))
    fq = f"{_quote_ident(schema)}.{_quote_ident(table)}"
    parts: list[str] = []
    params: list[Any] = []

    if filter_col and (min_value is not None or max_value is not None):
        col = _quote_ident(filter_col)
        if min_value is not None:
            parts.append(f"{col} >= ?")
            params.append(min_value)
        if max_value is not None:
            parts.append(f"{col} <= ?")
            params.append(max_value)

    if date_col and (date_min or date_max):
        col = _quote_ident(date_col)
        if date_min:
            parts.append(f"{col} >= ?")
            params.append(date_min)
        if date_max:
            parts.append(f"{col} <= ?")
            params.append(date_max)

    if cat_col and cat_value is not None and str(cat_value).strip() != "":
        parts.append(f"CAST({_quote_ident(cat_col)} AS NVARCHAR(MAX)) = ?")
        params.append(str(cat_value).strip())

    where = f" WHERE {' AND '.join(parts)}" if parts else ""
    sql = f"SELECT TOP ({cap}) * FROM {fq}{where}"
    conn = pyodbc.connect(_conn_str(), timeout=30)
    try:
        return pd.read_sql(sql, conn, params=params or None)
    finally:
        conn.close()


def valeurs_distinctes(schema: str, table: str, colonne: str, top: int = 500) -> list[str]:
    cap = max(1, min(int(top), 2000))
    fq = f"{_quote_ident(schema)}.{_quote_ident(table)}"
    col = _quote_ident(colonne)
    sql = f"SELECT DISTINCT TOP ({cap}) {col} AS v FROM {fq} WHERE {col} IS NOT NULL"
    conn = pyodbc.connect(_conn_str(), timeout=15)
    try:
        df = pd.read_sql(sql, conn)
    finally:
        conn.close()
    out: list[str] = []
    for x in df["v"].tolist():
        if pd.isna(x):
            continue
        out.append(str(x).strip())
    return sorted(set(out), key=lambda s: s.lower())


def extraire_supplier_schema(chemin: str) -> dict[str, Any]:
    """Écrit un extrait de schéma (tables + colonnes) au format JSON."""
    tables_df = lister_tables()
    tables_out: list[dict[str, Any]] = []
    for row in tables_df.itertuples(index=False):
        sch = str(row.TABLE_SCHEMA)
        tbl = str(row.TABLE_NAME)
        cols_df = lister_colonnes(sch, tbl)
        tables_out.append(
            {
                "schema": sch,
                "name": tbl,
                "columns": [
                    {"name": str(r.COLUMN_NAME), "type": str(r.DATA_TYPE)}
                    for r in cols_df.itertuples(index=False)
                ],
            }
        )
    payload = {"tables": tables_out}
    path = Path(chemin)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def kpi_fournisseurs() -> pd.DataFrame:
    """Agrégats fournisseur pour l'écran d'entraînement / prédiction (schéma Sougui_DWH)."""
    sql = """
    SELECT
        fa.id_fournisseur,
        COALESCE(
            NULLIF(LTRIM(RTRIM(df.nom_fournisseur)), ''),
            N'Fournisseur ' + CAST(fa.id_fournisseur AS NVARCHAR(20))
        ) AS nom_fournisseur,
        CAST(COUNT(*) AS FLOAT) AS frequence_commandes,
        CAST(SUM(fa.montant_ht_facture) AS FLOAT) AS montant_total_achat,
        CAST(AVG(fa.montant_ht_facture) AS FLOAT) AS panier_moyen,
        CAST(0 AS FLOAT) AS nombre_litiges,
        CAST(0 AS FLOAT) AS delai_moyen_livraison
    FROM Fact_Achat fa
    LEFT JOIN Dim_Fournisseur df ON fa.id_fournisseur = df.id_fournisseur
    GROUP BY fa.id_fournisseur, df.nom_fournisseur
    ORDER BY montant_total_achat DESC
    """
    conn = pyodbc.connect(_conn_str(), timeout=15)
    try:
        return pd.read_sql(sql, conn)
    finally:
        conn.close()
