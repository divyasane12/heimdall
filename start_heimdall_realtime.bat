@echo off
setlocal
cd /d "%~dp0"

echo Starting Heimdall realtime server...
start "Heimdall Server" cmd /k py -m uvicorn server:app --host 127.0.0.1 --port 8000 --reload

timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:8000"

echo Opened test page in browser.
echo Keep the "Heimdall Server" terminal running while testing.
endlocal

