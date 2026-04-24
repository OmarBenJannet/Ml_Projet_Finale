@echo off
cd /d "%~dp0"
REM Lance l'UI MLflow avec le Python du venv.
if exist ".venv\Scripts\python.exe" (
  set "PY=%~dp0.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
echo [MLflow] Python : %PY%
echo [MLflow] UI : http://127.0.0.1:5001/
echo [MLflow] CTRL+C pour arreter.
if not exist "mlruns" mkdir "mlruns"

set "MODE=%~1"
if /I "%MODE%"=="sqlite" goto SQLITE
if /I "%MODE%"=="db" goto SQLITE

REM Par defaut on utilise le backend filesystem (./mlruns) pour voir les runs existants.
echo [MLflow] Backend : .\mlruns (filesystem)
echo [MLflow] Astuce : pour utiliser SQLite, lance : run_mlflow.bat sqlite
"%PY%" -m mlflow ui --backend-store-uri ".\mlruns" --host 127.0.0.1 --port 5001
pause
exit /b 0

:SQLITE
echo [MLflow] Backend : sqlite:///mlflow.db
echo [MLflow] Artifacts : .\mlruns

"%PY%" -m mlflow db upgrade "sqlite:///mlflow.db"
if errorlevel 1 (
  echo [MLflow] ERREUR: Initialisation/migration de la DB SQLite impossible.
  if exist "mlflow.db" (
    echo [MLflow] Sauvegarde de mlflow.db corrompu puis recreation...
    ren "mlflow.db" "mlflow.db.bak_%RANDOM%"
  )
  "%PY%" -m mlflow db upgrade "sqlite:///mlflow.db"
  if errorlevel 1 (
    echo [MLflow] ECHEC: DB SQLite toujours invalide. Voir le trace ci-dessus.
    pause
    exit /b 1
  )
)
"%PY%" -m mlflow ui --backend-store-uri "sqlite:///mlflow.db" --default-artifact-root ".\mlruns" --host 127.0.0.1 --port 5001
pause
