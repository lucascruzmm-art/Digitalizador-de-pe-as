@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Execute INSTALAR.bat antes de iniciar.
  pause
  popd
  exit /b 1
)
.venv\Scripts\python.exe app.py
if errorlevel 1 pause
popd
