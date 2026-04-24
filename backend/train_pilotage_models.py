"""
Entraîne les modèles métier (classification / régression / clustering) dans artifacts/pilotage/.
À lancer après migration des données ou en CI : python train_pilotage_models.py

Utilise Sougui_DWH (ou SQL_DATABASE) ; en cas d'échec, matrice synthétique minimale.
"""
from __future__ import annotations

import sys

from services.pilotage_dwh import matrice_fournisseurs_features
from services.pilotage_ml import train_all_from_frame


def main() -> None:
    df, msg = matrice_fournisseurs_features()
    if df is None or df.empty:
        print("Échec chargement fournisseurs:", msg, file=sys.stderr)
        sys.exit(1)
    if msg:
        print("Note:", msg)
    try:
        report = train_all_from_frame(df)
    except Exception as e:
        print("Erreur entraînement:", e, file=sys.stderr)
        sys.exit(1)
    print("OK — artifacts/pilotage/ mis à jour.")
    for k, v in report.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
