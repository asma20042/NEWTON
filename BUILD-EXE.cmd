@echo off
setlocal
cd /d "%~dp0"
py -3.11 -E build_exe.py
if errorlevel 1 (
    echo Build failed. Do not bypass hash checks or Windows security.
    echo Send the error to the maintainer.
    pause
    exit /b 1
)
echo Build complete. Test dist\NEWTON\NEWTON.exe. This is UNSIGNED and NOT ready for public release.
pause
