@echo off
setlocal
pushd "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Instale Python 3.12 ou superior com o Python Launcher.
  pause
  popd
  exit /b 1
)
py -3 -m venv .venv
if errorlevel 1 goto erro
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto erro
echo Instalacao concluida. Execute INICIAR.bat.
pause
popd
exit /b 0
:erro
echo A instalacao nao foi concluida. Confira a mensagem acima.
pause
popd
exit /b 1
