@echo off
echo ====================================================
echo LANCEMENT DE SOUGUI BI (BACKEND + FRONTEND + MLFLOW)
echo ====================================================
cd %~dp0

echo Lancement du Backend Flask...
start "Backend Flask" cmd /k "cd backend & call .venv\Scripts\activate.bat & python app.py"

echo Lancement du Tableau de Bord MLflow...
start "Serveur MLflow" cmd /k "cd backend & call .venv\Scripts\activate.bat & python -m mlflow ui --backend-store-uri ""sqlite:///mlflow.db"" --default-artifact-root "".\mlruns"" --host 127.0.0.1 --port 5001"

echo Lancement du Frontend Angular...
start "Frontend Angular" cmd /k "cd frontend & npm run start"

echo ====================================================
echo Lancement en cours... Vous pouvez fermer cette fenetre.
echo Le Frontend s'ouvrira sur http://localhost:4200
echo Le Tableau de Bord MLflow sera sur http://localhost:5001
echo ====================================================
timeout /t 5
