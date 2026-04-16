@echo off
title h4ckR — Serveur FastAPI
echo.
echo  ================================================
echo   h4ckR — Demarrage du serveur API
echo  ================================================
echo.
call venv\Scripts\activate.bat
cd /d %~dp0..
echo [+] Serveur API sur http://localhost:8000
echo [+] Documentation : http://localhost:8000/docs
echo.
uvicorn server.main:app --reload --host 0.0.0.0 --port 8000
pause
