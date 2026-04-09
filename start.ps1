# ============================================================
#  AI Agent Telegram Bot — PowerShell Launcher
#  Right-click → "Run with PowerShell"
#  OR run in terminal: .\start.ps1
# ============================================================

$Host.UI.RawUI.WindowTitle = "AI Agent Telegram Bot"

function Write-Header {
    Write-Host ""
    Write-Host "  ╔══════════════════════════════════════════════════════╗" -ForegroundColor Cyan
    Write-Host "  ║         AI AGENT TELEGRAM BOT - LAUNCHER            ║" -ForegroundColor Cyan
    Write-Host "  ╚══════════════════════════════════════════════════════╝" -ForegroundColor Cyan
    Write-Host ""
}

function Write-Step($num, $text) {
    Write-Host "[$num/4] $text" -ForegroundColor Yellow
}

function Write-OK($text) {
    Write-Host "  ✔ $text" -ForegroundColor Green
}

function Write-Warn($text) {
    Write-Host "  ⚠ $text" -ForegroundColor Yellow
}

function Write-Err($text) {
    Write-Host "  ✘ $text" -ForegroundColor Red
}

Write-Header

# ── Step 1: Check Python ──────────────────────────────────
Write-Step 1 "Checking Python installation..."
try {
    $pyVersion = python --version 2>&1
    Write-OK "Found: $pyVersion"
} catch {
    Write-Err "Python is not installed or not in PATH."
    Write-Host "  Download from: https://www.python.org/downloads/" -ForegroundColor White
    Write-Host "  Make sure 'Add Python to PATH' is checked during install." -ForegroundColor White
    Read-Host "`nPress Enter to exit"
    exit 1
}
Write-Host ""

# ── Step 2: Check .env ────────────────────────────────────
Write-Step 2 "Checking configuration..."

if (-not (Test-Path ".env")) {
    Write-Warn ".env file not found! Copying from .env.example..."
    Copy-Item ".env.example" ".env"
    Write-Warn "IMPORTANT: Edit .env and add your TELEGRAM_TOKEN!"
    Write-Host ""
    Start-Process notepad ".env"
    Read-Host "  Save the file, then press Enter to continue"
}

# Check if token is still a placeholder
$envContent = Get-Content ".env" -Raw
if ($envContent -match "your_telegram_bot_token_here") {
    Write-Warn "TELEGRAM_TOKEN is not set in .env!"
    Write-Host "  Get a token from @BotFather on Telegram." -ForegroundColor White
    Start-Process notepad ".env"
    Read-Host "  After saving your token, press Enter to continue"
}

Write-OK "Configuration OK."
Write-Host ""

# ── Step 3: Virtual Environment ───────────────────────────
Write-Step 3 "Setting up virtual environment..."

if (-not (Test-Path "venv")) {
    Write-Host "  Creating virtual environment..." -ForegroundColor Gray
    python -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Failed to create virtual environment."
        Read-Host "Press Enter to exit"
        exit 1
    }
    Write-OK "Virtual environment created."
} else {
    Write-OK "Virtual environment already exists."
}

# Activate
& ".\venv\Scripts\Activate.ps1" 2>$null
if ($LASTEXITCODE -ne 0) {
    # Try alternate activation for restricted PS policies
    $env:PATH = "$(Resolve-Path '.\venv\Scripts');$env:PATH"
    $env:VIRTUAL_ENV = Resolve-Path ".\venv"
}

# Install dependencies
Write-Host "  Installing/verifying dependencies..." -ForegroundColor Gray
python -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Err "Failed to install dependencies. Check your internet connection."
    Read-Host "Press Enter to exit"
    exit 1
}
Write-OK "All dependencies installed."
Write-Host ""

# ── Step 4: Start Bot ─────────────────────────────────────
Write-Step 4 "Starting AI Agent Bot..."
Write-Host ""
Write-Host "  ┌─────────────────────────────────────────────────────┐" -ForegroundColor Cyan
Write-Host "  │   Bot is running! Open Telegram and message it.    │" -ForegroundColor Cyan
Write-Host "  │   Press Ctrl+C to stop the bot.                    │" -ForegroundColor Cyan
Write-Host "  └─────────────────────────────────────────────────────┘" -ForegroundColor Cyan
Write-Host ""

try {
    python main.py
} catch {
    Write-Err "Bot crashed: $_"
}

Write-Host ""
Write-Host "  Bot stopped. Check agent_bot.log for details." -ForegroundColor Yellow
Read-Host "Press Enter to exit"
