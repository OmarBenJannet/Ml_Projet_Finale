@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  set "PY=%~dp0.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
echo [Sougui] Tunnel ngrok - Flask doit deja tourner sur le port 5000 ^(run.bat^).
echo [Sougui] Python : %PY%
"%PY%" start_tunnel.py
pause
