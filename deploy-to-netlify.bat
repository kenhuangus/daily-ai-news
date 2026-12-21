@echo off
REM Deploy Daily Agentic AI News to Netlify
REM Run this after generating news locally

echo ========================================
echo Deploying to Netlify
echo ========================================
echo.

REM Check if Netlify CLI is installed
netlify --version >nul 2>&1
if errorlevel 1 (
    echo Netlify CLI not found. Installing...
    npm install -g netlify-cli
)

echo Deploying to Netlify...
netlify deploy --prod

if errorlevel 1 (
    echo ERROR: Deployment failed
    echo.
    echo Make sure you are logged in to Netlify:
    echo   netlify login
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo Deployment complete!
echo ========================================
echo.
echo Your site is live at:
echo https://celebrated-bombolone-a6f4c4.netlify.app
echo.
echo Latest news: /ai-news
echo Archive: /archive
echo.

pause