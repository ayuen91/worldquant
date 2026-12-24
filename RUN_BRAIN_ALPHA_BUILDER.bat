@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10+ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
python brain_alpha_builder.py
if errorlevel 1 (
  echo The application closed with an error.
  pause
)
