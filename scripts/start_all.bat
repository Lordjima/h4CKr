@echo off
title h4ckR — Demarrage complet
echo.
echo  ================================================
echo   h4ckR — Serveur + Jeu (deux fenetres)
echo  ================================================
echo.
call venv\Scripts\activate.bat 2>nul
cd /d %~dp0..

echo [+] Demarrage du serveur FastAPI en arriere-plan...
start "h4ckR Server" cmd /k "call venv\Scripts\activate.bat && uvicorn server.main:app --host 0.0.0.0 --port 8000"

echo [+] Attente du serveur (3 secondes)...
timeout /t 3 /nobreak >nul

echo [+] Lancement du jeu h4ckR...
python main.py
