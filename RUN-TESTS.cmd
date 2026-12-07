@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run SETUP.cmd first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -E -m unittest discover -v -p "test_*.py"
if errorlevel 1 (
    echo Tests failed. Do not publish.
    pause
    exit /b 1
)
echo Tests passed. Additional real Windows checks are still required.
pause
