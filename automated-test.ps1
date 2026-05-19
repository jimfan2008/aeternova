chcp 65001 | Out-Null
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8

Write-Host "========================================"
Write-Host "  Aeternova Test Automation Script"
Write-Host "========================================"
Write-Host ""

$ErrorActionPreference = "Continue"

Write-Host "[Step 1] Checking Docker..."
try {
    $result = docker version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Docker is running" -ForegroundColor Green
        Write-Host $result
    } else {
        Write-Host "[ERROR] Docker not found or not running" -ForegroundColor Red
        Write-Host $result
        exit 1
    }
} catch {
    Write-Host "[ERROR] Docker check failed: $_" -ForegroundColor Red
    exit 1
}
Write-Host ""

Write-Host "[Step 2] Stopping existing services..."
try {
    docker compose down 2>&1 | Out-Null
    Write-Host "[OK] Existing services stopped" -ForegroundColor Green
} catch {
    Write-Host "[WARN] Failed to stop services: $_" -ForegroundColor Yellow
}
Write-Host ""

Write-Host "[Step 3] Building and starting services..."
Write-Host "Using ports: Frontend=18080, Backend=39000"
Write-Host "This may take 5-15 minutes..."
Write-Host ""

try {
    $buildOutput = docker compose up -d --build 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Services built and started" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] Build failed!" -ForegroundColor Red
        Write-Host $buildOutput
        exit 1
    }
} catch {
    Write-Host "[ERROR] Build failed: $_" -ForegroundColor Red
    exit 1
}
Write-Host ""

Write-Host "[Step 4] Waiting for services to start (90 seconds)..."
Start-Sleep -Seconds 90
Write-Host "[OK] Wait complete" -ForegroundColor Green
Write-Host ""

Write-Host "[Step 5] Checking service status..."
docker compose ps
Write-Host ""

Write-Host "[Step 6] Checking backend health..."
$healthCheckUrl = "http://localhost:39000/health"
$maxRetries = 12
$retryDelay = 10
$success = $false

for ($i = 1; $i -le $maxRetries; $i++) {
    Write-Host "Health check attempt $i/$maxRetries..."
    try {
        $response = Invoke-WebRequest -Uri $healthCheckUrl -TimeoutSec 5 -UseBasicParsing 2>&1
        if ($response.StatusCode -eq 200) {
            Write-Host "[OK] Backend is healthy!" -ForegroundColor Green
            Write-Host "Response: $($response.Content)"
            $success = $true
            break
        }
    } catch {
        Write-Host "[RETRY] Backend not ready yet: $_"
    }
    if ($i -lt $maxRetries) {
        Start-Sleep -Seconds $retryDelay
    }
}

if (-not $success) {
    Write-Host "[ERROR] Backend health check failed after $maxRetries retries" -ForegroundColor Red
    Write-Host "Last 50 lines of backend logs:"
    docker compose logs aeternova-backend --tail=50
    exit 1
}
Write-Host ""

Write-Host "[Step 7] Checking frontend..."
try {
    $frontendResponse = Invoke-WebRequest -Uri "http://localhost:18080" -TimeoutSec 10 -UseBasicParsing 2>&1
    if ($frontendResponse.StatusCode -eq 200) {
        Write-Host "[OK] Frontend is accessible!" -ForegroundColor Green
    } else {
        Write-Host "[WARN] Frontend returned status code $($frontendResponse.StatusCode)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "[WARN] Frontend check failed: $_" -ForegroundColor Yellow
}
Write-Host ""

Write-Host "[Step 8] Running Python unit tests..."
try {
    $testResult = python -m pytest tests/backend/ -v --tb=short -x 2>&1
    Write-Host $testResult

    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Python unit tests passed!" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] Python tests failed!" -ForegroundColor Red
    }
} catch {
    Write-Host "[ERROR] Failed to run tests: $_" -ForegroundColor Red
}
Write-Host ""

Write-Host "[Step 9] Running Playwright tests..."
try {
    $playwrightResult = npx playwright test tests/e2e/e2e.spec.ts --reporter=list 2>&1
    Write-Host $playwrightResult

    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Playwright tests passed!" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] Playwright tests failed!" -ForegroundColor Red
    }
} catch {
    Write-Host "[WARN] Playwright tests failed or not configured: $_" -ForegroundColor Yellow
}
Write-Host ""

Write-Host "========================================"
Write-Host "  Test Execution Complete"
Write-Host "========================================"
Write-Host ""
Write-Host "Service URLs:" -ForegroundColor Cyan
Write-Host "  Frontend:    http://localhost:18080"
Write-Host "  Backend:     http://localhost:39000"
Write-Host "  Health:      http://localhost:39000/health"
Write-Host "  API Docs:   http://localhost:39000/docs"
Write-Host ""

Write-Host "Useful commands:" -ForegroundColor Cyan
Write-Host "  View logs:   docker compose logs -f"
Write-Host "  Stop:        docker compose down"
Write-Host "  Restart:     docker compose restart"
Write-Host ""
Write-Host "========================================"
Write-Host ""

exit 0
