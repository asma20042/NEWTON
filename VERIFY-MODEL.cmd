@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run SETUP.cmd first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -E setup_model.py --verify-existing
if errorlevel 1 (
    echo Verification failed. Existing model was not overwritten. Do not publish before reviewing the error.
    pause
    exit /b 1
)
echo Verification passed.
pause
