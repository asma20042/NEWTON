@echo off
setlocal
cd /d "%~dp0"
set "PIP_CONFIG_FILE=NUL"
if not exist "requirements-lock.txt" (
    echo Missing requirements-lock.txt. Run LOCK-DEPENDENCIES.cmd as the maintainer before release.
    goto failed
)
if not exist "requirements-tools.txt" (
    echo Missing requirements-tools.txt.
    goto failed
)
if not exist ".venv\Scripts\python.exe" (
    py -3.11 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -E -c "import sys,struct; sys.exit(0 if sys.platform=='win32' and sys.version_info[:2]==(3,11) and struct.calcsize('P')==8 else 1)"
if errorlevel 1 (
    echo NEWTON requires 64-bit CPython 3.11 for this lock file.
    goto failed
)
echo Updating pinned Python packaging tools...
".venv\Scripts\python.exe" -E -m pip --isolated --disable-pip-version-check install --index-url https://pypi.org/simple --no-cache-dir --require-hashes --only-binary=:all: -r requirements-tools.txt
if errorlevel 1 goto failed
echo Installing hash-locked NEWTON runtime dependencies...
".venv\Scripts\python.exe" -E -m pip --isolated --disable-pip-version-check install --index-url https://pypi.org/simple --no-cache-dir --require-hashes --no-build-isolation -r requirements-lock.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -E -m pip --isolated --disable-pip-version-check check
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -E setup_model.py
if errorlevel 1 goto failed
echo Setup complete. Run START-TRAY.cmd.
pause
exit /b 0
:failed
echo Setup failed. Do not disable Windows security or bypass hash checks. Share the error with the developer.
pause
exit /b 1
