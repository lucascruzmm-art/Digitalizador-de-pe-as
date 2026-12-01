@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.15 "robosisbajud_integrado_5func_v1.PY"
if errorlevel 1 pause
