@echo off
cd /d "%~dp0"
set MODEL=qwen3.5:4b

echo.
echo ============================================
echo      ARITHMETRIX - OLLAMA LOCAL AI SETUP
echo ============================================
echo.

where ollama >nul 2>nul
if errorlevel 1 (
    echo Ollama has not been installed.
    echo Opening the official Ollama download page...
    start "" "https://ollama.com/download"
    echo Install Ollama, then run this file again.
    pause
    exit /b 1
)

echo This setup will replace ai_backend\.env with the safe Ollama defaults.
echo No Gemini API key or login is needed.
if not exist "ai_backend" mkdir "ai_backend"
copy /Y "ai_backend\.env.example" "ai_backend\.env" >nul

echo.
echo Downloading model %MODEL% ...
echo This may take several minutes depending on your internet connection.
ollama pull %MODEL%
if errorlevel 1 (
    echo.
    echo Model download failed. Check your internet connection and Ollama installation.
    pause
    exit /b 1
)

echo.
echo Ollama model is ready.
echo Configuration saved to ai_backend\.env
echo Next:
echo 1. Run run_backend.bat
echo 2. Open http://127.0.0.1:8001/health
echo 3. Run run_web.bat or run_desktop.bat in another window.
echo.
pause
