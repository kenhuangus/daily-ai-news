@echo off
REM Daily Agentic AI News - Scheduled Task Script
REM Generates news, extracts images, pushes to GitHub, deploys to Netlify.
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

REM 2. Commit and push to GitHub (backup + history)
git add -A >> daily-run.log 2>&1
git commit -m "Daily briefing %DATE:~10,4%%DATE:~4,2%%DATE:~7,2%" >> daily-run.log 2>&1
git pull --rebase origin main >> daily-run.log 2>&1
git push >> daily-run.log 2>&1

REM 3. Deploy to Netlify
netlify deploy --prod >> daily-run.log 2>&1

echo Run finished: %DATE% %TIME% >> daily-run.log
exit /b 0