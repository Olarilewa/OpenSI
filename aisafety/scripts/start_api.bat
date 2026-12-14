@echo off
REM Starts the OpenSI records server for a LOCAL pilot on this computer only. Leave this window open while you work.
REM Double-click this file, or run it from the aisafety folder. Press Ctrl+C to stop.
cd /d "%~dp0.."
set AISAFETY_DEV_AUTH=1
set AISAFETY_API_TOKEN=local-pilot-token-change-me
echo Starting the records server on http://127.0.0.1:8000 (local pilot only, never put this on the internet)
python -m uvicorn aisafety.api.main:app --port 8000
pause
