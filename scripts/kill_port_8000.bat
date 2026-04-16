@echo off
echo Arret des processus sur le port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 "') do (
    echo Arret PID %%a
    taskkill /PID %%a /F 2>nul
)
echo.
echo Port 8000 libere.
