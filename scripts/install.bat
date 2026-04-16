@echo off
title h4ckR — Installation
echo.
echo  ================================================
echo   h4ckR — Installation des dependances
echo  ================================================
echo.

if not exist "venv" (
    echo [+] Creation de l'environnement virtuel...
    python -m venv venv
)

echo [+] Activation venv...
call venv\Scripts\activate.bat

echo [+] Installation des packages...
pip install -r requirements.txt

echo.
echo  [OK] Installation terminee !
echo  Lancez start_all.bat pour demarrer le jeu.
echo.
pause
