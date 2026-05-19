# ================================================================================
# Aeternova Production Environment Stop Script
# 停止生产环境的 PowerShell 脚本
# ================================================================================

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Aeternova - 停止生产环境" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 警告确认
Write-Host "警告：此操作将停止所有生产环境服务！" -ForegroundColor Red
$confirm = Read-Host "请输入 'YES' 确认停止"

if ($confirm -ne "YES") {
    Write-Host "! 操作已取消" -ForegroundColor Yellow
    exit 0
}

Write-Host ""

# 检查是否有运行的容器
$containers = docker compose ps --quiet 2>$null

if (-not $containers) {
    Write-Host "! 生产环境未运行" -ForegroundColor Yellow
    exit 0
}

Write-Host "[1/2] 停止生产环境..." -ForegroundColor Yellow
docker compose down

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ 生产环境已停止" -ForegroundColor Green
} else {
    Write-Host "! 停止过程中出现警告" -ForegroundColor Yellow
}

# 询问是否清理数据
Write-Host ""
$cleanup = Read-Host "是否清理所有数据？（这将删除所有持久化数据）(y/N)"

if ($cleanup -eq "y" -or $cleanup -eq "Y") {
    Write-Host ""
    Write-Host "[2/2] 清理所有数据..." -ForegroundColor Yellow
    Write-Host "警告：这将删除所有持久化数据，此操作不可恢复！" -ForegroundColor Red
    $confirmCleanup = Read-Host "请输入 'DELETE' 确认删除所有数据"
    
    if ($confirmCleanup -eq "DELETE") {
        docker compose down -v
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ 所有数据已清理" -ForegroundColor Green
        } else {
            Write-Host "! 清理过程中出现警告" -ForegroundColor Yellow
        }
    } else {
        Write-Host "! 数据清理已取消" -ForegroundColor Yellow
    }
} else {
    Write-Host "✓ 数据已保留" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "✓ 操作完成" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
