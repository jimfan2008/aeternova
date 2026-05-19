@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Docker Compose Config Validation === > docker-debug.log 2>&1
docker compose -f docker-compose.test.yml config >> docker-debug.log 2>&1
echo EXIT_CODE_CONFIG=%ERRORLEVEL% >> docker-debug.log
echo. >> docker-debug.log
echo === Docker Compose Up === >> docker-debug.log 2>&1
docker compose -f docker-compose.test.yml --env-file .env.test up -d >> docker-debug.log 2>&1
echo EXIT_CODE_UP=%ERRORLEVEL% >> docker-debug.log
type docker-debug.log
