@echo off
setlocal
REM Daily Agentic AI News - Scheduled Task Script
REM Runs every day at 6:00 AM ET.
REM Generates news, extracts real images, deploys to Netlify.
REM Fully local - no GitHub involved.
REM No interactive prompts - safe for Windows Task Scheduler.

cd /d "C:\Users\kenhu\research\daily-news-automation"

set "PYTHONUTF8=1"
set "PATH=C:\Program Files\nodejs;C:\Users\kenhu\AppData\Roaming\npm;%PATH%"

set "PYTHON_EXE=C:\Users\kenhu\ComfyUI\.venv\Scripts\python.exe"
set "NETLIFY_CMD=C:\Users\kenhu\AppData\Roaming\npm\netlify.cmd"
REM Keep log OUTSIDE the Netlify publish directory so logging never mutates files mid-deploy
set "LOG_FILE=C:\Users\kenhu\research\daily-news-run.log"

echo ============================================ >> "%LOG_FILE%"
echo Run started: %DATE% %TIME% >> "%LOG_FILE%"

REM 1. Generate news briefing with real images
if exist "%PYTHON_EXE%" (
    "%PYTHON_EXE%" generate-briefing.py >> "%LOG_FILE%" 2>&1
) else (
    call python generate-briefing.py >> "%LOG_FILE%" 2>&1
)
if errorlevel 1 (
    echo ERROR: news generation failed >> "%LOG_FILE%"
    exit /b 1
)

REM 2. Deploy to Netlify (must use call for .cmd shim)
if exist "%NETLIFY_CMD%" (
    call "%NETLIFY_CMD%" deploy --prod >> "%LOG_FILE%" 2>&1
) else (
    call netlify deploy --prod >> "%LOG_FILE%" 2>&1
)
if errorlevel 1 (
    echo ERROR: Netlify deploy failed >> "%LOG_FILE%"
    exit /b 1
)

echo Run finished: %DATE% %TIME% >> "%LOG_FILE%"
exit /b 0
