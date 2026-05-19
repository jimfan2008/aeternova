@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   Aeternova Test - Step 1: Docker
echo ========================================
docker version
if errorlevel 1 (
    echo [ERROR] Docker not running!
    pause
    exit /b 1
)
echo [OK] Docker is running

echo.
echo ========================================
echo   Step 2: Stop existing services
echo ========================================
docker compose down
echo [OK] Done

echo.
echo ========================================
echo   Step 3: Build and start services
echo ========================================
echo This may take 5-15 minutes...
docker compose up -d --build
if errorlevel 1 (
    echo [ERROR] Build failed!
    pause
    exit /b 1
)
echo [OK] Services started

echo.
echo ========================================
echo   Step 4: Wait for services (60s)
echo ========================================
timeout /t 60 /nobreak

echo.
echo ========================================
echo   Step 5: Check status
echo ========================================
docker compose ps

echo.
echo ========================================
echo   Step 6: Check backend health
echo ========================================
:CHECK_HEALTH
timeout /t 5 /nobreak
curl -s http://localhost:39000/health >nul
if errorlevel 1 (
    echo [WAIT] Backend not ready, checking again...
    goto CHECK_HEALTH
)
echo [OK] Backend is healthy!

echo.
echo ========================================
echo   Step 7: Check frontend
echo ========================================
curl -s http://localhost:18080 >nul
if errorlevel 1 (
    echo [WARN] Frontend check failed
) else (
    echo [OK] Frontend is accessible
)

echo.
echo ========================================
echo   Step 8: Run Python tests
echo ========================================
python -m pytest tests/backend/ -v --tb=short -x
if errorlevel 1 (
    echo [ERROR] Tests failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo   ALL TESTS PASSED!
echo ========================================
echo.
echo Service URLs:
echo   Frontend: http://localhost:18080
echo   Backend:  http://localhost:39000
echo   Health:   http://localhost:39000/health
echo.
pause
