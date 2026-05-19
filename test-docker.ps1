$ErrorActionPreference = "Continue"
$outputEncoding = [System.Text.Encoding]::UTF8
Set-Location "e:\code\aeternova"

Write-Host "=== Step 1: Validate docker-compose.test.yml ===" -ForegroundColor Cyan
$result1 = docker compose -f docker-compose.test.yml config 2>&1
$result1 | ForEach-Object { Write-Host $_ }
Write-Host "Exit code: $LASTEXITCODE"

Write-Host "`n=== Step 2: Try starting docker compose ===" -ForegroundColor Cyan
$result2 = docker compose -f docker-compose.test.yml --env-file .env.test up -d 2>&1
$result2 | ForEach-Object { Write-Host $_ }
Write-Host "Exit code: $LASTEXITCODE"
