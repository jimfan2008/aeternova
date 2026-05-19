Write-Host "Stopping Aeternova..." -ForegroundColor Yellow

# Stop frontend
Get-Process -Name "node" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match "vite" } |
    Stop-Process -Force -ErrorAction SilentlyContinue
Write-Host "  ✓ Frontend stopped" -ForegroundColor Green

# Stop Docker
docker compose -f docker-compose.prod.yml down 2>&1 | Out-Null
Write-Host "  ✓ Docker containers stopped" -ForegroundColor Green

Write-Host ""
Write-Host "Aeternova stopped." -ForegroundColor Cyan
