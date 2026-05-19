@echo off
chcp 65001 >nul
cd /d "e:\code\aeternova"

echo ========================================
echo   Aeternova 自动化测试
echo ========================================
echo.

echo [步骤1] 检查Docker...
docker version
if errorlevel 1 (
    echo [错误] Docker未运行！请先启动Docker Desktop
    pause
    exit /b 1
)
echo [成功] Docker正在运行
echo.

echo [步骤2] 停止现有服务...
docker compose down
echo [成功] 服务已停止
echo.

echo [步骤3] 构建并启动服务...
echo 使用端口: 前端=18080, 后端=39000
echo 这可能需要5-15分钟...
docker compose up -d --build
if errorlevel 1 (
    echo [错误] 构建失败！
    pause
    exit /b 1
)
echo [成功] 服务构建并启动完成
echo.

echo [步骤4] 等待服务启动 (90秒)...
timeout /t 90 /nobreak
echo [成功] 等待完成
echo.

echo [步骤5] 检查服务状态...
docker compose ps
echo.

echo [步骤6] 检查后端健康状态...
:健康检查
timeout /t 10 /nobreak
curl -s http://localhost:39000/health >nul
if errorlevel 1 (
    echo [重试] 后端未就绪，继续检查...
    goto 健康检查
)
echo [成功] 后端健康检查通过！
echo.

echo [步骤7] 检查前端...
curl -s http://localhost:18080 >nul
if errorlevel 1 (
    echo [警告] 前端检查失败
) else (
    echo [成功] 前端可访问
)
echo.

echo [步骤8] 运行Python单元测试...
python -m pytest tests/backend/ -v --tb=short -x
if errorlevel 1 (
    echo [错误] Python测试失败
) else (
    echo [成功] Python测试通过
)
echo.

echo [步骤9] 运行Playwright测试...
npx playwright test tests/e2e/e2e.spec.ts --reporter=list
if errorlevel 1 (
    echo [警告] Playwright测试失败或未配置
) else (
    echo [成功] Playwright测试通过
)
echo.

echo ========================================
echo   测试执行完成！
echo ========================================
echo.
echo 服务地址:
echo   前端:    http://localhost:18080
echo   后端:    http://localhost:39000
echo   健康检查: http://localhost:39000/health
echo   API文档: http://localhost:39000/docs
echo.
echo 常用命令:
echo   查看日志: docker compose logs -f
echo   停止:     docker compose down
echo   重启:    docker compose restart
echo.
pause
