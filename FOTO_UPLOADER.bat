@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - Foto-Uploader

rem Startet die Bedienoberflaeche im Browser (tools\uploader.py).
rem Dieses Fenster muss offen bleiben, solange der Uploader benutzt wird.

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
    echo  Der Foto-Uploader wurde mit einem Fehler beendet - siehe Meldung oben.
    pause
)
exit /b

:nopython
echo.
echo  FEHLER: Python wurde nicht gefunden.
echo.
echo  Einmalige Installation:
echo    1. Im Browser oeffnen:  https://www.python.org/downloads/
echo    2. "Download Python 3.x" anklicken und den Installer starten.
echo    3. WICHTIG: im ersten Fenster "Add python.exe to PATH" anhaken.
echo    4. "Install Now" anklicken, danach FOTO_UPLOADER.bat erneut starten.
echo.
pause
exit /b 1
