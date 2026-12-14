@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Sorusturma Celiski ve Delil Analizi (Yerel Web Arayuzu)
echo   Adres: http://127.0.0.1:8765
echo   Kapatmak icin bu pencereyi kapatabilir veya Ctrl+C basabilirsiniz.
echo ============================================================
py -3 arayuz.py
if errorlevel 1 (
    echo.
    echo Python 3 bulunamadi veya sunucu baslatilamadi.
    pause
)
