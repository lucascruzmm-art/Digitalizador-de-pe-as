@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Execute instalar_bibliotecas.bat primeiro.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" robo_relacionamento.py
if errorlevel 1 pause
