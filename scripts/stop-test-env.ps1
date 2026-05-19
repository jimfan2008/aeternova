# ================================================================================
# Aeternova Test Environment Stop Script
# 停止测试环境的 PowerShell 脚本
# ================================================================================

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Aeternova - 停止测试环境" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查是否有运行的容器
$containers = docker compose -f docker-compose.test.yml ps --quiet 2>$null

if (-not $containers) {
    Write-Host "! 测试环境未运行" -ForegroundColor Yellow
    exit 0
}

Write-Host "[1/2] 停止测试环境..." -ForegroundColor Yellow
docker compose -f docker-compose.test.yml down

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ 测试环境已停止" -ForegroundColor Green
} else {
    Write-Host "! 停止过程中出现警告" -ForegroundColor Yellow
}

# 询问是否清理数据
Write-Host ""
$cleanup = Read-Host "是否清理测试数据？(y/N)"

if ($cleanup -eq "y" -or $cleanup -eq "Y") {
    Write-Host ""
    Write-Host "[2/2] 清理测试数据..." -ForegroundColor Yellow
    docker compose -f docker-compose.test.yml down -v
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ 测试数据已清理" -ForegroundColor Green
    } else {
        Write-Host "! 清理过程中出现警告" -ForegroundColor Yellow
    }
} else {
    Write-Host "✓ 测试数据已保留" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "✓ 操作完成" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
