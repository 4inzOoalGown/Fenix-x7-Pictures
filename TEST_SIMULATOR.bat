@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - Test im Simulator

rem Startet den Garmin Connect IQ Simulator (Teil des SDK) und laedt
rem bin\PhotoGallery.prg. Vorher BUILD_APP.bat ausfuehren.

set "PYEXE="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYEXE=py -3"
if not defined PYEXE (
    python --version >nul 2>&1
    if not errorlevel 1 set "PYEXE=python"
)
if not defined PYEXE (
    echo  FEHLER: Python wurde nicht gefunden. Siehe README_DE.txt.
    pause
    exit /b 1
)

%PYEXE% "%~dp0tools\build.py" --simulator
echo.
pause
