@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Sorusturma Celiski Tespiti - Tasinabilir Windows .exe Paketleyici
echo ============================================================

set "PY_CMD="
python --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
) else (
    py -3 --version >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo Hata: Python 3 bulunamadi.
    pause
    exit /b 1
)

%PY_CMD% -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo PyInstaller kurulu degil. Kurmak icin:
    echo   %PY_CMD% -m pip install pyinstaller
    pause
    exit /b 1
)

echo Paketleme basliyor...
%PY_CMD% -m PyInstaller --clean --noconfirm sorusturma_celiski.spec
if errorlevel 1 (
    echo Paketleme basarisiz oldu.
    pause
    exit /b 1
)

echo.
%PY_CMD% -c "import hashlib, pathlib; p=pathlib.Path('dist/SorusturmaCeliskiTespiti.exe'); h=hashlib.sha256(p.read_bytes()).hexdigest(); pathlib.Path('dist/SorusturmaCeliskiTespiti.exe.sha256').write_text(f'{h}  {p.name}\n', encoding='utf-8'); print(f'SHA-256: {h}')"
echo Basarili! Tasinabilir uygulama ve SHA-256 ozeti hazir:
echo   dist\SorusturmaCeliskiTespiti.exe
echo   dist\SorusturmaCeliskiTespiti.exe.sha256
echo Python kurulu olmayan Windows bilgisayarlarda dogrudan calisir.
pause
