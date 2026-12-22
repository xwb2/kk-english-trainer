@echo off
cd /d "%~dp0"
python app.py 2>nul
if errorlevel 1 (
  echo.
  echo Python not found. Please install Python 3.8+ from https://www.python.org/downloads/
  echo (check "Add Python to PATH" during installation), then run this file again.
  echo.
  pause
)
