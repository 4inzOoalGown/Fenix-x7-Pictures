@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - App erstellen

echo.
echo  ==============================================================
echo   Photo Gallery fuer Garmin Fenix 7X
echo   Bilder aus dem Ordner "photos" verarbeiten und App erstellen
echo  ==============================================================
echo.

rem ---- Python suchen (zuerst der offizielle Python-Launcher "py") ----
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
    echo  Alles erledigt. Die App liegt in:  bin\PhotoGallery.prg
    echo  Zum Installieren die Uhr anschliessen und INSTALL_APP.bat starten.
) else (
    echo  Es ist ein Fehler aufgetreten - siehe Meldung oben.
    echo  Hilfe: README_DE.txt, Abschnitt "Fehlerbehebung".
)
echo.
pause
exit /b %RC%

:nopython
echo  FEHLER: Python wurde nicht gefunden.
echo.
echo  Python wird fuer die Bildverarbeitung benoetigt. Einmalige Installation:
echo    1. Im Browser oeffnen:  https://www.python.org/downloads/
echo    2. "Download Python 3.x" anklicken und den Installer starten.
echo    3. WICHTIG: im ersten Fenster das Haekchen
echo       "Add python.exe to PATH" setzen.
echo    4. "Install Now" anklicken und warten.
echo    5. Dieses Fenster schliessen und BUILD_APP.bat erneut starten.
echo.
echo  Hinweis: Falls sich beim Start von "python" der Microsoft Store oeffnet,
echo  ist Python noch nicht richtig installiert - bitte wie oben vorgehen.
echo.
pause
exit /b 1
