@echo off
title h4ckR — Build .exe
echo.
echo  ================================================
echo   h4ckR — PyInstaller Build vers .exe
echo  ================================================
echo.
call venv\Scripts\activate.bat
cd /d %~dp0..

echo [+] Build avec PyInstaller...
pyinstaller ^
    --onefile ^
    --windowed ^
    --name "h4ckR" ^
    --icon "client\assets\images\logo.ico" ^
    --add-data "client\assets;client\assets" ^
    --add-data ".env;." ^
    --hidden-import "pyttsx3.drivers" ^
    --hidden-import "pyttsx3.drivers.sapi5" ^
    --hidden-import "pygame" ^
    --hidden-import "pygame_ce" ^
    --collect-all pyttsx3 ^
    main.py

echo.
echo  [OK] .exe genere dans : dist\h4ckR.exe
echo.
pause
