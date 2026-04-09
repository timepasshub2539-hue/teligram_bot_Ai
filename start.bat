@echo off
title AI Agent Telegram Bot
color 0A

echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║         AI AGENT TELEGRAM BOT - LAUNCHER            ║
echo  ╚══════════════════════════════════════════════════════╝
echo.

:: ── Step 1: Check Python ──────────────────────────────────
echo [1/4] Checking Python installation...
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo.
    echo  ERROR: Python is not installed or not in PATH.
    echo  Download Python 3.10+ from: https://www.python.org/downloads/
    echo  Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version') do echo  Found: %%i
echo.

:: ── Step 2: Check .env file ───────────────────────────────
echo [2/4] Checking configuration...
if not exist ".env" (
    echo  WARNING: .env file not found!
    echo  Copying .env.example to .env...
    copy ".env.example" ".env" >nul
    echo.
    echo  IMPORTANT: Please edit .env and add your TELEGRAM_TOKEN before continuing.
    echo  Opening .env file for editing...
    start notepad ".env"
    echo.
    echo  After saving .env, press any key to continue...
    pause >nul
)

:: Check if TELEGRAM_TOKEN is still placeholder
findstr /C:"your_telegram_bot_token_here" ".env" >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo.
    echo  WARNING: TELEGRAM_TOKEN is not set in .env!
    echo  Please edit .env and replace "your_telegram_bot_token_here" with your bot token.
    echo  Get a token from @BotFather on Telegram.
    echo.
    echo  Opening .env for editing...
    start notepad ".env"
    echo  Press any key after saving your token...
    pause >nul
)
echo  Configuration OK.
echo.

:: ── Step 3: Setup virtual environment ─────────────────────
echo [3/4] Setting up virtual environment...
if not exist "venv\" (
    echo  Creating virtual environment...
    python -m venv venv
    if %ERRORLEVEL% neq 0 (
        echo  ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo  Virtual environment created.
) else (
    echo  Virtual environment already exists.
)

:: Activate venv
call venv\Scripts\activate.bat

:: Install / update dependencies
echo  Installing dependencies from requirements.txt...
python -m pip install -q -r requirements.txt
if %ERRORLEVEL% neq 0 (
    echo  ERROR: Failed to install dependencies.
    pause
    exit /b 1
)
echo  Dependencies OK.
echo.

:: ── Step 4: Start the bot ─────────────────────────────────
echo [4/4] Starting AI Agent Bot...
echo.
echo  ┌─────────────────────────────────────────────────┐
echo  │  Bot is running! Open Telegram and message it.  │
echo  │  Press Ctrl+C to stop.                          │
echo  └─────────────────────────────────────────────────┘
echo.

python main.py

:: If bot exits/crashes
echo.
echo  Bot stopped. Exit code: %ERRORLEVEL%
echo  Check agent_bot.log for details.
echo.
pause
