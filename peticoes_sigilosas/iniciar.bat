@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.15 "robo_retira_sigilo_peticao_v1.py"
if errorlevel 1 pause
