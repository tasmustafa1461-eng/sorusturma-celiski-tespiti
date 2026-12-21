@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Sorusturma Celiski ve Delil Analizi - Kurulum
echo ============================================================
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0kur.ps1"
if errorlevel 1 (
    echo.
    echo Kurulum sirasinda bir hata olustu.
    pause
    exit /b 1
)
echo.
pause
