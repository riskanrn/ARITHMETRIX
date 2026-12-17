@echo off
cd /d "%~dp0"

if not exist "ai_backend\.env" (
    copy "ai_backend\.env.example" "ai_backend\.env" >nul
    echo Created ai_backend\.env from the Ollama example configuration.
)

echo.
echo Checking Ollama installation...
where ollama >nul 2>nul
if errorlevel 1 (
    echo WARNING: Ollama command was not found.
    echo Install Ollama from https://ollama.com/download
    echo The FastAPI backend will still start, and the game can use offline questions.
) else (
    echo Ollama command found.
    echo Configured model: check AI_MODEL in ai_backend\.env
    echo Check installed models with: ollama list
)

echo.
py -m pip install -r ai_backend\requirements.txt
py -m uvicorn ai_backend.app:app --host 127.0.0.1 --port 8001 --reload
pause
