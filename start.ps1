param(
    [switch]$NoDocker,
    [switch]$NoFrontend
)

$ErrorActionPreference = "Continue"
$rootDir = $PSScriptRoot

Write-Host ""
Write-Host "  ╔══════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "  ║       Aeternova - One-Click Startup         ║" -ForegroundColor Cyan
Write-Host "  ╚══════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# ── Step 1: Docker ──────────────────────────────────────────────────────────
if (-not $NoDocker) {
    Write-Host "[1/3] Starting Docker containers..." -ForegroundColor Yellow

    $composeFile = if (Test-Path "$rootDir\docker-compose.prod.yml") {
        "-f docker-compose.prod.yml"
    } else { "" }

    docker compose $composeFile up -d 2>&1 | Out-Null

    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ Docker containers started" -ForegroundColor Green
    } else {
        Write-Host "  ⚠ Docker may need attention (trying anyway)" -ForegroundColor Yellow
    }

    # Wait for healthy
    Start-Sleep -Seconds 3
    docker compose $composeFile ps --format "table {{.Name}}\t{{.Status}}" 2>&1
    Write-Host ""
} else {
    Write-Host "[1/3] Skipping Docker (-NoDocker)" -ForegroundColor Gray
}

# ── Step 2: Backend Health ───────────────────────────────────────────────────
Write-Host "[2/3] Verifying backend..." -ForegroundColor Yellow
$backendLogs = docker logs aeternova-backend 2>&1 | Select-String -Pattern "ready|loaded|error"
if ($backendLogs) {
    Write-Host "  ✓ Backend is running" -ForegroundColor Green
    $backendLogs | ForEach-Object { Write-Host "    $_" -ForegroundColor Gray }
} else {
    Write-Host "  ⚠ Backend may still be starting..." -ForegroundColor Yellow
}
Write-Host ""

# ── Step 3: Frontend ─────────────────────────────────────────────────────────
if (-not $NoFrontend) {
    Write-Host "[3/3] Starting frontend dev server..." -ForegroundColor Yellow

    Push-Location "$rootDir\frontend"

    # Install deps if missing
    if (-not (Test-Path "node_modules/vite")) {
        Write-Host "  Installing frontend dependencies..." -ForegroundColor Gray
        $env:NODE_ENV = "development"
        npm install 2>&1 | Out-Null
    }

    # Kill any existing vite process
    Get-Process -Name "node" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match "vite" } |
        Stop-Process -Force -ErrorAction SilentlyContinue

    # Start vite
    $env:NODE_ENV = "development"
    $psi = Start-Process -NoNewWindow -PassThru -FilePath "node_modules/.bin/vite.cmd" `
        -ArgumentList "--host 0.0.0.0 --port 3000"

    Start-Sleep -Seconds 4
    Pop-Location

    if (-not $psi.HasExited) {
        Write-Host "  ✓ Frontend dev server started" -ForegroundColor Green
    } else {
        Write-Host "  ⚠ Frontend may have issues" -ForegroundColor Yellow
    }
} else {
    Write-Host "[3/3] Skipping Frontend (-NoFrontend)" -ForegroundColor Gray
}

# ── Summary ──────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "  ╔══════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "  ║              Aeternova is RUNNING            ║" -ForegroundColor Cyan
Write-Host "  ╚══════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Frontend:  http://localhost:3000" -ForegroundColor White
Write-Host "  Backend:   http://localhost:39000 (API)" -ForegroundColor White
Write-Host "             ws://localhost:8765 (WebSocket)" -ForegroundColor White
Write-Host "  Postgres:  localhost:5433" -ForegroundColor White
Write-Host "  Redis:     localhost:6380" -ForegroundColor White
Write-Host ""
Write-Host "  Stop:      .\stop.ps1" -ForegroundColor Gray
Write-Host ""
