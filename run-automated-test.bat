@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   Aeternova Automated Test Execution
echo ========================================
echo.

cd /d "%~dp0"

echo [Step 1] Checking Docker...
docker version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker not found or not running
    echo Please start Docker Desktop first
    exit /b 1
)
echo [OK] Docker is running
echo.

echo [Step 2] Stopping existing services...
docker compose down >nul 2>&1
echo [OK] Existing services stopped
echo.

echo [Step 3] Starting services...
echo Using ports: Frontend=18080, Backend=39000
echo This may take several minutes...
docker compose up -d --build
if errorlevel 1 (
    echo [ERROR] Failed to start services
    exit /b 1
)
echo [OK] Services started
echo.

echo [Step 4] Waiting for services to be ready...
echo Waiting 60 seconds for initial startup...
timeout /t 60 /nobreak >nul
echo.

echo [Step 5] Checking service status...
docker compose ps
echo.

echo [Step 6] Checking backend health...
set HEALTH_CHECK_URL=http://localhost:39000/health
set MAX_RETRIES=10
set RETRY_COUNT=0

:CHECK_HEALTH
timeout /t 5 /nobreak >nul
curl -s %HEALTH_CHECK_URL% >nul 2>&1
if errorlevel 1 (
    set /a RETRY_COUNT+=1
    if %RETRY_COUNT% lss %MAX_RETRIES% (
        echo [RETRY] Health check failed, retry %RETRY_COUNT%/%MAX_RETRIES%...
        goto CHECK_HEALTH
    ) else (
        echo [ERROR] Backend health check failed after %MAX_RETRIES% retries
        docker compose logs aeternova-backend --tail=50
        exit /b 1
    )
)
echo [OK] Backend is healthy
echo.

echo [Step 7] Checking frontend...
curl -s http://localhost:18080 >nul 2>&1
if errorlevel 1 (
    echo [WARN] Frontend check failed, but continuing...
) else (
    echo [OK] Frontend is accessible
)
echo.

echo [Step 8] Running Python unit tests...
if exist ".venv" (
    call .venv\Scripts\activate.bat
    python -m pytest tests/backend/ -v --tb=short -x
) else (
    python -m pytest tests/backend/ -v --tb=short -x
)
echo.

echo ========================================
echo   Test Execution Complete
echo ========================================
echo.
echo Service URLs:
echo   Frontend:    http://localhost:18080
echo   Backend:     http://localhost:39000
echo   Health:      http://localhost:39000/health
echo   API Docs:    http://localhost:39000/docs
echo.
echo To run Playwright tests manually:
echo   npx playwright test tests/e2e/e2e.spec.ts --reporter=list
echo.
pause
