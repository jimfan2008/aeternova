@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   Aeternova Automated Test Execution
echo ========================================
echo.

echo [Step 1] Checking Docker...
docker version
if errorlevel 1 (
    echo [ERROR] Docker not found or not running
    pause
    exit /b 1
)
echo [OK] Docker is running
echo.

echo [Step 2] Stopping existing services...
docker compose down
echo [OK] Existing services stopped
echo.

echo [Step 3] Building and starting services...
echo Using ports: Frontend=18080, Backend=39000
echo This may take 5-15 minutes...
docker compose up -d --build
if errorlevel 1 (
    echo [ERROR] Build failed
    pause
    exit /b 1
)
echo [OK] Services built and started
echo.

echo [Step 4] Waiting for services to start (90 seconds)...
timeout /t 90 /nobreak
echo [OK] Wait complete
echo.

echo [Step 5] Checking service status...
docker compose ps
echo.

echo [Step 6] Checking backend health...
set HEALTH_URL=http://localhost:39000/health
set MAX_RETRIES=12
set RETRY_COUNT=0

:CHECK_HEALTH
set /a RETRY_COUNT+=1
if %RETRY_COUNT% gtr 1 (
    echo [RETRY %RETRY_COUNT%/%MAX_RETRIES%] Checking health...
    timeout /t 10 /nobreak
)
curl -s %HEALTH_URL% >nul 2>&1
if errorlevel 1 (
    if %RETRY_COUNT% lss %MAX_RETRIES% (
        goto CHECK_HEALTH
    ) else (
        echo [ERROR] Backend health check failed
        echo Last 50 lines of backend logs:
        docker compose logs aeternova-backend --tail=50
        pause
        exit /b 1
    )
)
echo [OK] Backend is healthy!
echo.

echo [Step 7] Checking frontend...
curl -s http://localhost:18080 >nul 2>&1
if errorlevel 1 (
    echo [WARN] Frontend check failed
) else (
    echo [OK] Frontend is accessible
)
echo.

echo [Step 8] Running Python unit tests...
python -m pytest tests/backend/ -v --tb=short -x
if errorlevel 1 (
    echo [ERROR] Python tests failed
) else (
    echo [OK] Python tests passed
)
echo.

echo [Step 9] Running Playwright tests...
npx playwright test tests/e2e/e2e.spec.ts --reporter=list
if errorlevel 1 (
    echo [WARN] Playwright tests failed or not configured
) else (
    echo [OK] Playwright tests passed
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
echo Useful commands:
echo   View logs:   docker compose logs -f
echo   Stop:        docker compose down
echo   Restart:     docker compose restart
echo.
pause
