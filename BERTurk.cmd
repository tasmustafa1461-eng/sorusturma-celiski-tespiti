@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
set "HF_HUB_DISABLE_TELEMETRY=1"
set "HF_HUB_DISABLE_IMPLICIT_TOKEN=1"
set "PY=%LOCALAPPDATA%\CeliskiNLP\venv\Scripts\python.exe"
if exist "%PY%" goto models
set "PY=%~dp0.venv\Scripts\python.exe"
if exist "%~dp0.venv\berturk.ok" if exist "%PY%" goto models
echo Python 3.12 ve internet gerekli. Ilk kurulum birkac dakika surebilir.
where py >nul 2>&1
if errorlevel 1 (
    python -m venv "%~dp0.venv"
) else (
    py -3.12 -m venv "%~dp0.venv"
)
if errorlevel 1 goto fail
"%PY%" -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 goto fail
"%PY%" -m pip install transformers==4.57.1 sentencepiece==0.2.3 huggingface-hub==0.36.2 protobuf
if errorlevel 1 goto fail
echo ok>"%~dp0.venv\berturk.ok"
:models
echo BERTurk ve mDeBERTa kontrol ediliyor. Eksik modeller indirilecek.
"%PY%" "%~dp0berturk_kur.py"
if errorlevel 1 goto fail
set "INPUT=%~f1"
if not defined INPUT set "INPUT=%~dp0ornek_berturk.txt"
set "HF_HUB_OFFLINE=1"
"%PY%" "%~dp0calistir.py" "%INPUT%" --berturk --ai-nli
if errorlevel 1 goto fail
if not defined NLP_NO_PAUSE pause
exit /b 0
:fail
echo Kurulum veya analiz tamamlanamadi. README.md dosyasina bakin.
if not defined NLP_NO_PAUSE pause
exit /b 1
