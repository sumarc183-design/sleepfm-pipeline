@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Environnement Python absent. Consulter docs\INTERFACE.md
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "scripts\sleepfm_desktop.py"
