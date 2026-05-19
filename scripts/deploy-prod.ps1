# ================================================================================
# Aeternova Production Deployment Script
# 生产环境部署 PowerShell 脚本
# ================================================================================

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Aeternova - 生产环境部署脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Docker 是否可用
Write-Host "[1/8] 检查 Docker 环境..." -ForegroundColor Yellow
try {
    docker version | Out-Null
    Write-Host "✓ Docker 已安装并运行" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker 未运行或未安装" -ForegroundColor Red
    exit 1
}

# 检查 Docker Compose 是否可用
Write-Host "[2/8] 检查 Docker Compose..." -ForegroundColor Yellow
try {
    docker compose version | Out-Null
    Write-Host "✓ Docker Compose 已安装" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker Compose 不可用" -ForegroundColor Red
    exit 1
}

# 检查 .env 文件
Write-Host "[3/8] 检查环境配置文件..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Write-Host "! 找不到 .env 文件，尝试使用 .env.example 作为模板..." -ForegroundColor Yellow
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "! 已创建 .env 文件，请在继续部署前修改其中的配置值" -ForegroundColor Yellow
        Write-Host "! 修改完成后重新运行此脚本" -ForegroundColor Yellow
        exit 0
    } else {
        Write-Host "✗ 找不到 .env.example 文件" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "✓ 环境配置文件已存在: .env" -ForegroundColor Green
}

# 创建必要的目录
Write-Host "[4/8] 创建必要目录..." -ForegroundColor Yellow
$directories = @("logs", "uploads", "data", "backups")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "✓ 创建目录: $dir" -ForegroundColor Green
    } else {
        Write-Host "✓ 目录已存在: $dir" -ForegroundColor Green
    }
}

# 拉取最新镜像或构建镜像
Write-Host "[5/8] 拉取/构建 Docker 镜像..." -ForegroundColor Yellow
docker compose pull

if ($LASTEXITCODE -ne 0) {
    Write-Host "! 拉取镜像失败，尝试构建镜像..." -ForegroundColor Yellow
    docker compose build
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ 构建镜像失败" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "✓ 镜像拉取/构建成功" -ForegroundColor Green
}

# 停止现有服务
Write-Host "[6/8] 停止现有服务..." -ForegroundColor Yellow
docker compose down
Write-Host "✓ 现有服务已停止" -ForegroundColor Green

# 启动服务
Write-Host "[7/8] 启动服务..." -ForegroundColor Yellow
Write-Host "这可能需要几分钟，请耐心等待..." -ForegroundColor Gray

docker compose up -d

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ 服务启动失败" -ForegroundColor Red
    exit 1
}

Write-Host "✓ 服务已启动" -ForegroundColor Green

# 等待服务健康检查
Write-Host "[8/8] 等待服务健康检查..." -ForegroundColor Yellow
$maxAttempts = 60
$attempt = 0
$allHealthy = $false

while ($attempt -lt $maxAttempts -and -not $allHealthy) {
    $attempt++
    $status = docker compose ps --format "json" | ConvertFrom-Json
    
    $allHealthy = $true
    foreach ($container in $status) {
        if ($container.State -ne "running" -and $container.Name -ne "aeternova-milvus-etcd" -and $container.Name -ne "aeternova-milvus-minio") {
            $allHealthy = $false
            break
        }
    }
    
    if (-not $allHealthy) {
        Write-Host "  等待服务就绪... ($attempt/$maxAttempts)" -ForegroundColor Gray
        Start-Sleep -Seconds 5
    }
}

if ($allHealthy) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "✓ 生产环境部署成功！" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "服务信息：" -ForegroundColor Cyan
    Write-Host "  Aeternova API:   http://localhost:39000" -ForegroundColor White
    Write-Host "  WebSocket:       ws://localhost:8765" -ForegroundColor White
    Write-Host "  Neo4j Console:   http://localhost:7474" -ForegroundColor White
    Write-Host ""
    Write-Host "常用命令：" -ForegroundColor Cyan
    Write-Host "  查看服务状态:    docker compose ps" -ForegroundColor White
    Write-Host "  查看日志:        docker compose logs -f" -ForegroundColor White
    Write-Host "  停止服务:        docker compose down" -ForegroundColor White
    Write-Host "  重启服务:        docker compose restart" -ForegroundColor White
    Write-Host ""
} else {
    Write-Host "! 部分服务未能在规定时间内就绪，请检查日志" -ForegroundColor Yellow
    Write-Host "! 运行以下命令查看详细信息：" -ForegroundColor Yellow
    Write-Host "  docker compose ps" -ForegroundColor White
    Write-Host "  docker compose logs" -ForegroundColor White
}
