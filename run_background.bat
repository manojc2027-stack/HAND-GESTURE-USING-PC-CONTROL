@echo off
cd /d "%~dp0"
rem Console illaama background-la run. Log: nira.log | Stop: Ctrl+Shift+Q  or  stop.bat
start "" pythonw main.py
