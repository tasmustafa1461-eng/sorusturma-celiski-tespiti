@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Sorusturma Celiski ve Delil Analizi (Yerel Web Arayuzu)
echo   Adres: http://127.0.0.1:8765 (mesgulse otomatik bos port)
echo   Kapatmak icin bu pencereyi kapatabilir veya Ctrl+C basabilirsiniz.
echo ============================================================

set "PY_CMD="
py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=py -3"
) else (
    python --version >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=python"
    )
)

if "%PY_CMD%"=="" (
    echo.
    echo Hata: Python 3 bulunamadi ^(ne 'py -3' ne 'python' calisti^).
    echo Lutfen Python 3 kurup PATH'e ekleyin: https://www.python.org/downloads/
    pause
    exit /b 1
)

%PY_CMD% arayuz.py
if errorlevel 1 (
    echo.
    echo Sunucu baslatilamadi veya hata ile kapandi.
    pause
)
