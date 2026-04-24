"""
Entraîne le Random Forest (meilleur modèle retenu) et écrit scaler.pkl + rf_model.pkl.
1) Essaie la base Sougui_DWH ; 2) sinon données synthétiques (démo).

  python train_model.py              # base puis repli synthétique si échec
  python train_model.py --demo       # uniquement données synthétiques (rapide, sans SQL)
"""
import argparse
import joblib
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

SERVER = r"DESKTOP-G68V9AE\OMAR"
DATABASE = "Sougui_DWH"
CONN_STR = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;"

QUERY = """
SELECT id_fournisseur, COUNT(*) as Nb_Achats,
       SUM(montant_ht_facture) as Total_Depense,
       AVG(montant_ht_facture) as Panier_Moyen
FROM Fact_Achat GROUP BY id_fournisseur
"""


def load_from_database():
    import pyodbc

    conn = pyodbc.connect(CONN_STR, timeout=8)
    try:
        df = pd.read_sql(QUERY, conn)
    finally:
        conn.close()
    if df is None or len(df) < 4:
        raise ValueError("Pas assez de lignes dans Fact_Achat")
    return df


def load_synthetic():
    rng = np.random.RandomState(42)
    n = 80
    df = pd.DataFrame({
        "id_fournisseur": np.arange(1, n + 1),
        "Nb_Achats": rng.poisson(12, n),
        "Total_Depense": np.maximum(rng.normal(12000, 4000, n), 500),
        "Panier_Moyen": np.maximum(rng.normal(1000, 300, n), 100),
    })
    return df


def train_and_save(df: pd.DataFrame):
    df = df.copy()
    df["Label"] = (df["Total_Depense"] > df["Total_Depense"].median()).astype(int)
    X = df[["Nb_Achats", "Total_Depense", "Panier_Moyen"]]
    y = df["Label"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    rf = RandomForestClassifier(n_estimators=100, random_state=42)
    rf.fit(X_train_scaled, y_train)

    acc = rf.score(X_test_scaled, y_test)
    joblib.dump(scaler, "scaler.pkl")
    joblib.dump(rf, "rf_model.pkl")
    print(f"OK - scaler.pkl et rf_model.pkl enregistres (precision test ~ {acc:.2f}).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--demo",
        action="store_true",
        help="Ne pas contacter SQL Server ; entraîner sur des données factices.",
    )
    args = ap.parse_args()

    if args.demo:
        df = load_synthetic()
        print("Données : synthétiques (--demo).")
    else:
        try:
            df = load_from_database()
            print("Données : base SQL Server.")
        except Exception as e:
            print(f"Base indisponible ({e}) — repli sur données synthétiques.", file=sys.stderr)
            df = load_synthetic()
            print("Données : synthétiques.")
    train_and_save(df)


if __name__ == "__main__":
    main()
