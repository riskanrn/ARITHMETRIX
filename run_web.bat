@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
set ARITHMETRIX_AI_URL=http://127.0.0.1:8001
py -m pip install -r requirements-web.txt
py -m pygbag --ume_block=0 ARITHMETRIX_Game
pause
