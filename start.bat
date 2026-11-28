@echo off
REM Double-click this file to start the DataPulse dashboard on Windows.
cd /d "%~dp0"
python -m pip install -r requirements.txt
python api.py
pause
