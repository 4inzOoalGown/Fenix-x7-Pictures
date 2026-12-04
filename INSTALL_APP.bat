@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Photo Gallery - copy to the watch

echo.
echo  ==============================================================
echo   Photo Gallery - install on the Garmin Fenix 7 / 7X
echo  ==============================================================
echo.

if not exist "%~dp0bin\PhotoGallery.prg" (
    echo  ERROR: the app file bin\PhotoGallery.prg is missing.
    echo  Please start BUILD_APP.bat first and wait for "DONE".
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
echo  PowerShell is not available - please install manually:
echo.
echo   1. Connect the watch to the PC with the USB cable.
echo   2. Open File Explorer and click "This PC" on the left.
echo   3. Open the watch ("fenix 7X"), then "Primary" or "Internal Storage".
echo   4. Open the folder GARMIN and inside it the folder Apps.
echo   5. Copy bin\PhotoGallery.prg from this project folder into GARMIN\Apps.
echo   6. Wait until copying has finished, then unplug the cable.
echo.
pause
exit /b 1
