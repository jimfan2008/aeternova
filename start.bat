@echo off
setlocal EnableDelayedExpansion

REM ================================================================================
REM Aeternova 一键启动脚本 (Windows)
REM 用法: start.bat [选项]
REM   --dev        开发模式（本地启动）
REM   --prod       生产模式（Docker Compose全栈启动）
REM   --stop       停止所有服务
REM   --status     查看服务状态
REM   --logs       查看日志
REM   --reset      重置所有数据（危险！）
REM ================================================================================

set "PROJECT_DIR=%~dp0"
set "BACKEND_DIR=%PROJECT_DIR%backend"
set "FRONTEND_DIR=%PROJECT_DIR%frontend"

if "%1"=="" set "MODE=--dev"
if not "%1"=="" set "MODE=%1"

if "%MODE%"=="--dev" goto start_dev
if "%MODE%"=="--prod" goto start_prod
if "%MODE%"=="--stop" goto stop_services
if "%MODE%"=="--status" goto show_status
if "%MODE%"=="--logs" goto show_logs
if "%MODE%"=="--reset" goto reset_data
goto usage

:start_dev
echo.
echo [INFO] ===== Aeternova 开发模式启动 =====
echo.

REM 1. 检查Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.11+ 未安装
    exit /b 1
)
for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo [OK] Python: %%v

REM 2. 检查Node.js
where node >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js 18+ 未安装
    exit /b 1
)
for /f "tokens=*" %%v in ('node --version 2^>^&1') do echo [OK] Node.js: %%v

REM 3. 配置环境
if not exist "%PROJECT_DIR%.env" (
    echo [INFO] 初始化 .env 配置文件...
    copy "%PROJECT_DIR%.env.example" "%PROJECT_DIR%.env" >nul
    echo [WARN] 已从 .env.example 创建 .env，请根据需要修改配置
)

REM 4. 创建日志目录
if not exist "%PROJECT_DIR%logs" mkdir "%PROJECT_DIR%logs"

REM 5. 启动基础设施（Docker，可选）
where docker >nul 2>&1
if %errorlevel% equ 0 (
    docker info >nul 2>&1
    if !errorlevel! equ 0 (
        echo [INFO] 启动基础设施（Docker）...
        docker compose -f "%PROJECT_DIR%docker-compose.yml" up -d postgres redis mongo neo4j milvus-standalone kafka minio --wait --wait-timeout 120 2>nul
        if !errorlevel! equ 0 (
            echo [OK] 基础设施已启动
        ) else (
            echo [WARN] 部分基础设施启动失败，将使用内存模式
        )
    ) else (
        echo [WARN] Docker未运行，基础设施将使用内存模式
    )
) else (
    echo [WARN] Docker未安装，基础设施将使用内存模式
)

REM 6. 运行数据库迁移
echo [INFO] 运行数据库迁移...
if exist "%PROJECT_DIR%alembic.ini" (
    pushd "%PROJECT_DIR%"
    python -m alembic upgrade head 2>nul
    if !errorlevel! equ 0 (
        echo [OK] 数据库迁移完成
    ) else (
        echo [WARN] 数据库迁移失败（数据库可能未就绪）
    )
    popd
)

REM 7. 启动后端
echo [INFO] 启动后端服务 (http://localhost:39000)...
start "Aeternova Backend" /min cmd /c "cd /d "%PROJECT_DIR%" && set PYTHONPATH=%BACKEND_DIR% && python -m uvicorn backend.main:app --host 0.0.0.0 --port 39000 --reload > "%PROJECT_DIR%logs\backend.log" 2>&1"

REM 8. 安装前端依赖
if not exist "%FRONTEND_DIR%\node_modules" (
    echo [INFO] 安装前端依赖...
    pushd "%FRONTEND_DIR%"
    call npm install --prefer-offline 2>nul
    if !errorlevel! equ 0 (
        echo [OK] 前端依赖安装完成
    ) else (
        echo [WARN] 前端依赖安装失败
    )
    popd
) else (
    echo [OK] 前端依赖已就绪
)

REM 9. 启动前端
echo [INFO] 启动前端开发服务 (http://localhost:3000)...
start "Aeternova Frontend" /min cmd /c "cd /d "%FRONTEND_DIR%" && npm run dev > "%PROJECT_DIR%logs\frontend.log" 2>&1"

REM 10. 等待服务就绪
echo.
echo [INFO] 等待服务就绪...
timeout /t 5 /nobreak >nul

REM 11. 启动始祖数字员工冷启动
echo [INFO] 触发始祖数字员工冷启动...
timeout /t 2 /nobreak >nul
curl -s -X POST http://localhost:39000/api/v1/progenitor/bootstrap >nul 2>&1
if !errorlevel! equ 0 (
    echo [OK] 始祖数字员工冷启动已触发
) else (
    echo [WARN] 始祖数字员工冷启动需要后端完全就绪后手动触发
)

REM 12. 显示启动摘要
echo.
echo ============================================================
echo            Aeternova ^| 恒衍 系统已启动
echo ============================================================
echo   前端对话框:  http://localhost:3000
echo   后端API:     http://localhost:39000
echo   健康检查:    http://localhost:39000/health
echo   API文档:     http://localhost:39000/docs
echo   Neo4j浏览器: http://localhost:7474
echo   MinIO控制台: http://localhost:9001
echo ============================================================
echo   停止服务:    start.bat --stop
echo   查看状态:    start.bat --status
echo   查看日志:    start.bat --logs
echo ============================================================
echo.
goto end

:start_prod
echo.
echo [INFO] ===== Aeternova 生产模式启动 =====
echo.

where docker >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker未安装，生产模式需要Docker
    exit /b 1
)

docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker守护进程未运行
    exit /b 1
)

if not exist "%PROJECT_DIR%.env" (
    copy "%PROJECT_DIR%.env.example" "%PROJECT_DIR%.env" >nul
)

echo [INFO] 构建并启动所有服务（Docker Compose）...
docker compose -f "%PROJECT_DIR%docker-compose.yml" up -d --build --wait --wait-timeout 300

echo.
echo [OK] 所有服务已启动
echo.
echo ============================================================
echo            Aeternova ^| 恒衍 系统已启动(生产模式)
echo ============================================================
echo   前端对话框:  http://localhost:18080
echo   后端API:     http://localhost:39000/api
echo   健康检查:    http://localhost:39000/health
echo   Neo4j浏览器: http://localhost:7474
echo   MinIO控制台: http://localhost:9001
echo ============================================================
goto end

:stop_services
echo [INFO] 停止 Aeternova 服务...
taskkill /fi "WINDOWTITLE eq Aeternova Backend*" /f >nul 2>&1
taskkill /fi "WINDOWTITLE eq Aeternova Frontend*" /f >nul 2>&1

where docker >nul 2>&1
if %errorlevel% equ 0 (
    docker compose -f "%PROJECT_DIR%docker-compose.yml" down --remove-orphans >nul 2>&1
)

echo [OK] 所有服务已停止
goto end

:show_status
echo ===== Aeternova 服务状态 =====
echo.

curl -s --connect-timeout 2 http://localhost:39000/health >nul 2>&1
if !errorlevel! equ 0 (
    echo [OK] 后端HTTP就绪 (http://localhost:39000)
) else (
    echo [WARN] 后端HTTP未响应
)

curl -s --connect-timeout 2 http://localhost:3000 >nul 2>&1
if !errorlevel! equ 0 (
    echo [OK] 前端HTTP就绪 (http://localhost:3000)
) else (
    echo [WARN] 前端HTTP未响应
)

where docker >nul 2>&1
if %errorlevel% equ 0 (
    echo.
    docker compose -f "%PROJECT_DIR%docker-compose.yml" ps 2>nul
)
goto end

:show_logs
echo [INFO] 显示日志（Ctrl+C退出）...
if exist "%PROJECT_DIR%logs\backend.log" (
    echo === 后端日志 ===
    type "%PROJECT_DIR%logs\backend.log"
)
if exist "%PROJECT_DIR%logs\frontend.log" (
    echo === 前端日志 ===
    type "%PROJECT_DIR%logs\frontend.log"
)
goto end

:reset_data
echo [ERROR] 这将删除所有数据！
set /p confirm="输入 YES 继续: "
if not "%confirm%"=="YES" (
    echo [INFO] 已取消
    goto end
)
call :stop_services
echo [INFO] 删除所有数据...
where docker >nul 2>&1
if %errorlevel% equ 0 (
    docker compose -f "%PROJECT_DIR%docker-compose.yml" down -v --remove-orphans >nul 2>&1
)
if exist "%PROJECT_DIR%logs" rmdir /s /q "%PROJECT_DIR%logs"
if exist "%PROJECT_DIR%uploads" rmdir /s /q "%PROJECT_DIR%uploads"
echo [OK] 所有数据已重置
goto end

:usage
echo 用法: %~nx0 [--dev^|--prod^|--stop^|--status^|--logs^|--reset]
goto end

:end
endlocal
