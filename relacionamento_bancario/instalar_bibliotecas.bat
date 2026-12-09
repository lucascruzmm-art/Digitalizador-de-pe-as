@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto erro
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erro
echo Instalacao concluida. Abra iniciar_relacionamento.bat.
pause
exit /b 0
:erro
echo A instalacao nao foi concluida. Confira a mensagem acima.
pause
exit /b 1
