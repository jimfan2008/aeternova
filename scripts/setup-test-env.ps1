# ================================================================================
# Aeternova Test Environment Setup Script
# 用于设置测试环境的 PowerShell 脚本
# ================================================================================

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Aeternova - 测试环境设置脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Docker 是否可用
Write-Host "[1/5] 检查 Docker 环境..." -ForegroundColor Yellow
try {
    docker version | Out-Null
    Write-Host "✓ Docker 已安装并运行" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker 未运行或未安装，请先启动 Docker Desktop" -ForegroundColor Red
    exit 1
}

# 检查 Docker Compose 是否可用
Write-Host "[2/5] 检查 Docker Compose..." -ForegroundColor Yellow
try {
    docker compose version | Out-Null
    Write-Host "✓ Docker Compose 已安装" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker Compose 不可用" -ForegroundColor Red
    exit 1
}

# 创建必要的目录
Write-Host "[3/5] 创建必要目录..." -ForegroundColor Yellow
$directories = @("scripts", "logs", "uploads", "data")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "✓ 创建目录: $dir" -ForegroundColor Green
    } else {
        Write-Host "✓ 目录已存在: $dir" -ForegroundColor Green
    }
}

# 检查 .env.test 文件
Write-Host "[4/5] 检查环境配置文件..." -ForegroundColor Yellow
if (-not (Test-Path ".env.test")) {
    Write-Host "✗ 找不到 .env.test 文件" -ForegroundColor Red
    exit 1
} else {
    Write-Host "✓ 环境配置文件已存在: .env.test" -ForegroundColor Green
}

# 启动测试环境
Write-Host "[5/5] 启动测试环境..." -ForegroundColor Yellow
Write-Host "这可能需要几分钟，请耐心等待..." -ForegroundColor Gray

$envFile = ".env.test"
docker compose -f docker-compose.test.yml --env-file $envFile up -d

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "✓ 测试环境启动成功！" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "服务端口信息：" -ForegroundColor Cyan
    Write-Host "  PostgreSQL:     localhost:5432" -ForegroundColor White
    Write-Host "  Redis:          localhost:6379" -ForegroundColor White
    Write-Host "  MongoDB:        localhost:27017" -ForegroundColor White
    Write-Host "  Neo4j:          localhost:7474 (HTTP), 7687 (Bolt)" -ForegroundColor White
    Write-Host "  Milvus:         localhost:19530" -ForegroundColor White
    Write-Host "  Kafka:          localhost:9092" -ForegroundColor White
    Write-Host "  MinIO:          localhost:9002 (API), 9003 (Console)" -ForegroundColor White
    Write-Host "  ClickHouse:     localhost:8123" -ForegroundColor White
    Write-Host "  Elasticsearch:  localhost:9200" -ForegroundColor White
    Write-Host ""
    Write-Host "默认凭证：" -ForegroundColor Cyan
    Write-Host "  PostgreSQL:     test_user / test_password" -ForegroundColor White
    Write-Host "  MongoDB:        test_user / test_password" -ForegroundColor White
    Write-Host "  Neo4j:          neo4j / test_password" -ForegroundColor White
    Write-Host "  MinIO:          minioadmin / minioadmin" -ForegroundColor White
    Write-Host "  ClickHouse:     test_user / test_password" -ForegroundColor White
    Write-Host ""
    Write-Host "使用命令检查服务状态：" -ForegroundColor Cyan
    Write-Host "  docker compose -f docker-compose.test.yml ps" -ForegroundColor White
    Write-Host "  docker compose -f docker-compose.test.yml logs -f" -ForegroundColor White
    Write-Host ""
} else {
    Write-Host "✗ 测试环境启动失败" -ForegroundColor Red
    exit 1
}
