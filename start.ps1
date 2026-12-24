# One-click startup script for CMRTC College Chatbot (Windows PowerShell)
# Usage: .\start.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting CMRTC RAG Chatbot Backend (http://localhost:5001)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\Backend'; python main.py"

Write-Host "Starting CMRTC Chatbot Frontend (http://localhost:3000)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\Frontend'; npm run dev"

Write-Host ""
Write-Host "Both servers are launching in separate windows:" -ForegroundColor Yellow
Write-Host "  Backend API : http://localhost:5001/health"
Write-Host "  Web App     : http://localhost:3000"
