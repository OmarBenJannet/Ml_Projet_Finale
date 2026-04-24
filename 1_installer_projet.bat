@echo off
echo ====================================================
echo INSTALLATION DU PROJET (A FAIRE UNE SEULE FOIS)
echo ====================================================
cd %~dp0\backend
echo [1/2] Creation de l'environnement virtuel Python...
python -m venv .venv
echo [2/2] Installation des dependances (patientez)...
call .venv\Scripts\activate.bat
pip install -r requirements.txt
echo ====================================================
echo TERMINE ! Vous pouvez maintenant utiliser 2_lancer_projet.bat
echo ====================================================
pause
