@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - Foto-Uploader

set "PYEXE="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYEXE=py -3"
if not defined PYEXE (
    python --version >nul 2>&1
    if not errorlevel 1 set "PYEXE=python"
)
if not defined PYEXE goto :nopython

%PYEXE% "%~dp0tools\uploader.py" %*
if errorlevel 1 (
    echo.
    echo  The Foto-Uploader stopped with an error - see the message above.
    pause
)
exit /b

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
