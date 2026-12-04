@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - Auf die Uhr kopieren

echo.
echo  ==============================================================
echo   Photo Gallery - Installation auf der Garmin Fenix 7X
echo  ==============================================================
echo.

if not exist "%~dp0bin\PhotoGallery.prg" (
    echo  FEHLER: Die App-Datei bin\PhotoGallery.prg fehlt.
    echo  Bitte zuerst BUILD_APP.bat starten und warten, bis "FERTIG" erscheint.
    echo.
    pause
    exit /b 1
)

where powershell >nul 2>&1
if errorlevel 1 goto :manual

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\install_app.ps1" -PrgPath "%~dp0bin\PhotoGallery.prg"
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%

:manual
echo  PowerShell ist nicht verfuegbar - bitte manuell installieren:
echo.
echo   1. Uhr mit dem USB-Kabel an den PC anschliessen.
echo   2. Datei-Explorer oeffnen und links "Dieser PC" anklicken.
echo   3. Die Uhr ("fenix 7X") oeffnen, dann "Primary" bzw. "Interner Speicher".
echo   4. Den Ordner GARMIN und darin den Ordner Apps oeffnen.
echo   5. Die Datei bin\PhotoGallery.prg aus diesem Projektordner
echo      in den Ordner GARMIN\Apps kopieren.
echo   6. Warten, bis der Kopiervorgang fertig ist, dann das Kabel trennen.
echo.
pause
exit /b 1
