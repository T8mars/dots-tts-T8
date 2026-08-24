@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

set "PYTHONUTF8=1"
set "HF_HOME=%CD%\models\hf-cache"

if not exist ".runtime-venv\Scripts\python.exe" (
  echo ERROR: The local Python environment is missing.
  echo Run tools\prepare_windows_runtime.ps1 first.
  pause
  exit /b 1
)

set "MODEL=%CD%\models\dots.tts-soar"
if not exist "%MODEL%\model.safetensors" (
  echo ERROR: The SOAR model was not found at:
  echo %MODEL%
  echo Download it with scripts\t8_download_model.py or use the desktop launcher.
  pause
  exit /b 1
)

echo Starting T8star-Aix dots.tts WebUI...
".runtime-venv\Scripts\python.exe" apps\gradio\app.py --model-name-or-path "%MODEL%" --host 127.0.0.1 --port 7860 --execution-mode generate_stream --precision bfloat16 --skip-warmup
set "EXITCODE=%ERRORLEVEL%"
if not "%EXITCODE%"=="0" pause
exit /b %EXITCODE%
