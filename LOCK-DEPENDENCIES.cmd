@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run SETUP.cmd first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -E lock_dependencies.py
if errorlevel 1 (
    echo Lock generation failed. Do not bypass hash checks.
    pause
    exit /b 1
)
echo Dependency lock generated successfully.
pause
