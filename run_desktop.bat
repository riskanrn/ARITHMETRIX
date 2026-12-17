@echo off
cd /d "%~dp0ARITHMETRIX_Game"
py -m pip install -r requirements.txt
set ARITHMETRIX_AI_URL=http://127.0.0.1:8001
py main.py
pause
