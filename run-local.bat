@echo off
REM Daily Agentic AI News - Generate locally (interactive)
REM Fetches news, extracts real images from articles, builds the site.

cd /d "C:\Users\kenhu\research\daily-news-automation"

echo ========================================
echo Daily Agentic AI News Generator
echo ========================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

echo Generating news briefing with real article images...
python generate-briefing.py

if errorlevel 1 (
    echo ERROR: News generation failed
    pause
    exit /b 1
)

echo.
echo Done! Opening latest.html in your browser...
start latest.html
pause