@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - test in the simulator

set "PYEXE="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYEXE=py -3"
if not defined PYEXE (
    python --version >nul 2>&1
    if not errorlevel 1 set "PYEXE=python"
)
if not defined PYEXE (
    echo  ERROR: Python was not found.
    pause
    exit /b 1
)

%PYEXE% "%~dp0tools\build.py" --simulator
echo.
pause
