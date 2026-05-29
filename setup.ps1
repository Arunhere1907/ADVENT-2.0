# ADVENT 2.0 — Windows setup script
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot

Write-Host "=== ADVENT 2.0 Setup ===" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python not found. Install Python 3.8+ and add it to PATH."
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Error "Node.js/npm not found. Install Node.js 18+ from https://nodejs.org/"
}

Set-Location $Root

Write-Host "`n[1/4] Installing Python dependencies..." -ForegroundColor Yellow
python -m pip install -r requirements.txt

Write-Host "`n[2/4] Generating intent training data..." -ForegroundColor Yellow
python generate_intents.py

Write-Host "`n[3/4] Installing widget (Electron) dependencies..." -ForegroundColor Yellow
Set-Location (Join-Path $Root "widget")
npm install
Set-Location $Root

Write-Host "`n[4/4] Creating .env from template..." -ForegroundColor Yellow
$envFile = Join-Path $Root ".env"
$envExample = Join-Path $Root ".env.example"
if (-not (Test-Path $envFile)) {
    Copy-Item $envExample $envFile
    Write-Host "Created .env — edit it and add your GEMINI_API_KEY_1" -ForegroundColor Green
} else {
    Write-Host ".env already exists — skipped" -ForegroundColor Gray
}

Write-Host "`n=== Setup complete ===" -ForegroundColor Green
Write-Host "Next steps:"
Write-Host "  1. Edit .env and add your API keys"
Write-Host "  2. Run:  python main.py"
