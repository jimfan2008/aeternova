@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================
echo Step 1: Checking Docker
echo ==========================================

docker --version 2>nul
if errorlevel 1 (
    echo [ERROR] Docker is not installed or not in PATH
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not running. Please start Docker Desktop.
    exit /b 1
)
echo [OK] Docker is running

echo.
echo ==========================================
echo Step 2: Stopping existing containers
echo ==========================================

for /f "tokens=*" %%i in ('docker ps -a --filter "name=aeternova" --format "{{.Names}}" 2^>nul') do (
    echo Found container: %%i
)

docker-compose down 2>&1
if errorlevel 1 (
    echo [WARNING] Some issues occurred while stopping containers
) else (
    echo [OK] Containers stopped
)

echo.
echo ==========================================
echo Step 3: Building and starting all services
echo ==========================================

docker-compose up -d --build 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to start services
    exit /b 1
)

echo.
echo ==========================================
echo [SUCCESS] All services started!
echo ==========================================
echo.
echo Running containers:
docker-compose ps --format "table {{.Name}}\t{{.Status}}" 2>&1

echo.
echo Done.
