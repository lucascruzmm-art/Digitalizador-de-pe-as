@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.15 -m pip install -r requirements.txt
if errorlevel 1 (
  echo Falha na instalacao. Confira as mensagens acima.
) else (
  echo Bibliotecas instaladas. Execute iniciar.bat.
)
pause
