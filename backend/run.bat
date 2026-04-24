@echo off
cd /d "%~dp0"
REM Utilise le venv du projet si present (memes paquets que le projet, evite Python 3.14 global).
if exist ".venv\Scripts\python.exe" (
  set "PY=%~dp0.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
echo [Sougui] Python : %PY%

if not exist "scaler.pkl" (
  echo [Sougui] Creation des fichiers modele ^(train_model.py --demo^)...
  "%PY%" train_model.py --demo
  if errorlevel 1 exit /b 1
)
if not exist "rf_model.pkl" (
  echo [Sougui] Creation des fichiers modele...
  "%PY%" train_model.py --demo
  if errorlevel 1 exit /b 1
)
if not exist "artifacts\pilotage\classification.joblib" (
  echo [Sougui] Entrainement des modeles metier ^(artifacts/pilotage/^)...
  "%PY%" train_pilotage_models.py
  if errorlevel 1 exit /b 1
)
echo [Sougui] Demarrage Flask sur http://127.0.0.1:5000/
echo [Sougui] CTRL+C pour arreter.
"%PY%" app.py
pause
