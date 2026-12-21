@echo off
REM Daily Agentic AI News - Local Execution Script
REM Run this script to generate news briefing locally

echo ========================================
echo Daily Agentic AI News Generator
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11 or later
    pause
    exit /b 1
)

echo [1/4] Installing dependencies...
pip install -q requests beautifulsoup4 Pillow

echo [2/4] Generating news briefing...
python generate-briefing.py

if errorlevel 1 (
    echo ERROR: News generation failed
    pause
    exit /b 1
)

echo [3/4] News briefing generated successfully!
echo.

echo [4/4] Ready to deploy to Netlify
echo.
echo To deploy to Netlify, run:
echo   npx netlify-cli deploy --prod --dir=.
echo.
echo Or if you have Netlify CLI installed globally:
echo   netlify deploy --prod
echo.

echo ========================================
echo Done! Latest briefing: latest.html
echo Archive: archive/index.html
echo ========================================
echo.

pause