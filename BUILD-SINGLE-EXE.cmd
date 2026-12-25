@echo off
setlocal
cd /d "%~dp0"
py -3.11 -E build_single_exe.py
if errorlevel 1 (
    echo Build failed. Do not bypass hash checks or Windows security.
    pause
    exit /b 1
)
echo Single-file build complete.
echo Test dist-onefile\NEWTON.exe as a regular user. UNSIGNED - private test.
pause
