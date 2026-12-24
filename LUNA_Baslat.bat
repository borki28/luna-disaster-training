@echo off
chcp 65001 >nul
title LUNA - Afet Egitim ve Simulasyon Sunucusu
cd /d "%~dp0"

set "PORT=8787"
set "URL=http://127.0.0.1:%PORT%"
set "DASH_URL=http://127.0.0.1:%PORT%/dashboard.html"

echo ============================================================
echo   LUNA - VR / WebXR Afet Egitim ve AI Simulasyon Platformu
echo ============================================================
echo.

:: Port 8787 zaten aciksa dogrudan tarayiciyi ac
netstat -ano | findstr ":%PORT% " | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (
    echo [BILGI] LUNA sunucusu zaten %PORT% portunda calisiyor.
    echo [BILGI] Tarayici aciliyor: %URL%
    start "" "%URL%"
    timeout /t 3 /nobreak >nul
    exit /b 0
)

:: Python ortamini sec (.venv oncelikli)
set "PY_EXE=%~dp0.venv\Scripts\python.exe"
if not exist "%PY_EXE%" (
    echo [UYARI] .venv bulunamadi, sistem Python'u kullanilacak...
    set "PY_EXE=python"
)

echo [BASLATILIYOR] Sunucu: %URL%
echo [PANEL]        Kurumsal Analitik: %DASH_URL%
echo [DURDURMAK]    Bu pencereyi kapatin veya Ctrl+C tusuna basin.
echo.

:: 2 saniye sonra varsayilan tarayicida ac
start "" /b cmd /c "timeout /t 2 /nobreak >nul && start "" "%URL%""

"%PY_EXE%" demo\server.py %PORT%

echo.
echo [BILGI] Sunucu durduruldu.
pause
