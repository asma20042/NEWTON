@echo off
setlocal
cd /d "%~dp0"
echo Building NEWTON Focus Edition - Windows x64 release candidate
echo This may take several minutes. Tests and a frozen GUI smoke test are automatic.
py -3.11 -E build_single_exe.py
if errorlevel 1 (
    echo Build or test failed. No new validated release candidate was produced.
    echo Do not bypass hash checks or Windows security.
    pause
    exit /b 1
)
echo.
echo Candidate files are in dist-onefile.
echo Unsigned release candidate. The build checked known locked-package advisories. Real device validation remains necessary.
explorer "%~dp0dist-onefile"
pause
