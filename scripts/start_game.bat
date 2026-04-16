@echo off
title h4ckR — Jeu
echo.
echo  ================================================
echo   h4ckR — Lancement du jeu
echo  ================================================
echo.
echo [+] Liberation du port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 " 2^>nul') do (
    taskkill /PID %%a /F 2>nul
)
cd /d %~dp0..
call venv\Scripts\activate.bat
echo [+] Lancement de h4ckR...
python main.py
pause
