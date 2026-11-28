@echo off
title HumanType - Authentic Keystroke Simulator
cd /d "%~dp0"

echo =======================================================
echo   HumanType - Authentic Document Keystroke Simulator
echo =======================================================

:: Check for python
where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set PY_CMD=python
    goto RUN
)

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set PY_CMD=py
    goto RUN
)

echo [ERROR] Python was not found on your system!
echo Please download and install Python from https://www.python.org/
echo Make sure to check "Add Python to PATH" during installation.
echo.
pause
exit /b 1

:RUN
echo Starting HumanType server...
%PY_CMD% app.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo HumanType exited with an error.
    pause
)
