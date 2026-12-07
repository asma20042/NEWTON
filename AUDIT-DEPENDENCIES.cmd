@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run SETUP.cmd first.
    pause
    exit /b 1
)
if not exist ".audit-venv\Scripts\python.exe" (
    py -3.11 -m venv .audit-venv
    if errorlevel 1 goto failed
)
".audit-venv\Scripts\python.exe" -m pip --isolated --disable-pip-version-check install --index-url https://pypi.org/simple pip-audit
if errorlevel 1 goto failed
".audit-venv\Scripts\python.exe" -m pip_audit --strict --path ".venv\Lib\site-packages"
if errorlevel 1 goto failed
echo Audit passed for currently known package advisories, not a safety guarantee.
pause
exit /b 0
:failed
echo Audit could not pass. Do not publish until the findings have been reviewed.
pause
exit /b 1
