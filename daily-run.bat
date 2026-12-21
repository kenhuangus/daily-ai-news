@echo off
REM Daily Agentic AI News - Scheduled Task Script
REM Generates news, extracts real images, deploys to Netlify.
REM Fully local - no GitHub involved.
REM No interactive prompts - safe for Windows Task Scheduler.

cd /d "C:\Users\kenhu\research\daily-news-automation"

echo ============================================ >> daily-run.log
echo Run started: %DATE% %TIME% >> daily-run.log

REM 1. Generate news briefing with real images
python generate-briefing.py >> daily-run.log 2>&1
if errorlevel 1 (
    echo ERROR: news generation failed >> daily-run.log
    exit /b 1
)

REM 2. Deploy to Netlify
netlify deploy --prod >> daily-run.log 2>&1

echo Run finished: %DATE% %TIME% >> daily-run.log
exit /b 0