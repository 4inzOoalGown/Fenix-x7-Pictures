@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - build the app

echo.
echo  ==============================================================
echo   Photo Gallery for Garmin Fenix 7 / 7X
echo   Process the pictures in "photos" and build the app
echo  ==============================================================
echo.

set "PYEXE="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYEXE=py -3"
if not defined PYEXE (
    python --version >nul 2>&1
    if not errorlevel 1 set "PYEXE=python"
)
if not defined PYEXE goto :nopython

%PYEXE% "%~dp0tools\build.py" %*
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo  All done. The app is in:  bin\PhotoGallery.prg
    echo  To install it, connect the watch and start INSTALL_APP.bat.
) else (
    echo  An error occurred - see the message above.
)
echo.
pause
exit /b %RC%

:nopython
echo.
echo  ERROR: Python was not found.
echo.
echo  One-time setup:
echo    1. Open https://www.python.org/downloads/
echo    2. Click "Download Python 3.x" and start the installer.
echo    3. IMPORTANT: tick "Add python.exe to PATH" in the first window.
echo    4. Click "Install Now", then start this file again.
echo.
echo  Easier: use the Windows program from
echo  https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest
echo.
pause
exit /b 1
