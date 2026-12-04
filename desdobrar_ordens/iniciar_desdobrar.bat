@echo off
cd /d "%~dp0"
py -3 robo_desdobrar.py
if errorlevel 1 pause
