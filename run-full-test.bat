@echo off
chcp 65001 >nul
echo ========================================
echo   Aeternova Full Test Automation
echo ========================================
echo.

echo [Step 1] Checking Docker...
docker version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker not found or not running
    echo Please start Docker Desktop first
    pause
    exit /b 1
)
echo [OK] Docker is running
echo.

echo [Step 2] Starting test environment...
echo This may take several minutes...
docker compose -f docker-compose.test.yml --env-file .env.test up -d
if errorlevel 1 (
    echo [ERROR] Failed to start test environment
    pause
    exit /b 1
)
echo [OK] Docker services started
echo.

echo [Step 3] Waiting for services to be ready...
echo Waiting 30 seconds for initial startup...
timeout /t 30 /nobreak >nul
echo.

echo [Step 4] Checking service status...
docker compose -f docker-compose.test.yml ps
echo.

echo [Step 5] Creating virtual environment...
if not exist ".venv" (
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment exists
)
echo.

echo [Step 6] Activating virtual environment and installing dependencies...
call .venv\Scripts\activate.bat
cd backend
echo Installing dependencies...
pip install langgraph langchain langchain-core pydantic pydantic-settings httpx redis psycopg2-binary pymongo neo4j kafka-python minio clickhouse-driver elasticsearch python-dotenv pytest pytest-asyncio pytest-mock pytest-cov
cd ..
echo [OK] Dependencies installed
echo.

echo [Step 7] Running tests...
python -m pytest tests/ -v --tb=short
echo.

echo ========================================
echo   Test Environment Ready
echo ========================================
echo.
echo Services:
echo   PostgreSQL:     localhost:5432
echo   Redis:          localhost:6379
echo   MongoDB:        localhost:27017
echo   Neo4j:          localhost:7474, 7687
echo   Milvus:         localhost:19530
echo   Kafka:          localhost:9092
echo   MinIO:          localhost:9002, 9003
echo   ClickHouse:     localhost:8123
echo   Elasticsearch:  localhost:9200
echo.
echo Useful Commands:
echo   Check status:   docker compose -f docker-compose.test.yml ps
echo   View logs:      docker compose -f docker-compose.test.yml logs -f
echo   Stop env:       scripts\stop-test-env.ps1
echo   Run tests:      python -m pytest tests/ -v
echo.
pause
