$ErrorActionPreference = "Continue"

Write-Host "=== Step 1: Checking Docker ===" -ForegroundColor Cyan

try {
    $version = docker --version 2>&1
    if ($version) {
        Write-Host "Docker is installed: $version" -ForegroundColor Green
    }
} catch {
    Write-Host "Docker command not found" -ForegroundColor Red
    exit 1
}

try {
    $info = docker info 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Docker is running" -ForegroundColor Green
    } else {
        Write-Host "Docker is NOT running" -ForegroundColor Red
        Write-Host "Please start Docker Desktop first" -ForegroundColor Yellow
        exit 1
    }
} catch {
    Write-Host "Docker is NOT running" -ForegroundColor Red
    Write-Host "Please start Docker Desktop first" -ForegroundColor Yellow
    exit 1
}

Write-Host "`n=== Step 2: Stopping existing aeternova containers ===" -ForegroundColor Cyan

$containers = docker ps -a --filter "name=aeternova" --format "{{.Names}}" 2>&1
if ($containers) {
    Write-Host "Found aeternova containers:" -ForegroundColor Yellow
    $containers | ForEach-Object { Write-Host "  - $_" }
    
    Write-Host "Stopping containers..." -ForegroundColor Yellow
    docker-compose down 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Containers stopped successfully" -ForegroundColor Green
    } else {
        Write-Host "Warning: Some issues occurred while stopping containers" -ForegroundColor Yellow
    }
} else {
    Write-Host "No existing aeternova containers found" -ForegroundColor Green
}

Write-Host "`n=== Step 3: Starting all services ===" -ForegroundColor Cyan

Write-Host "Building and starting containers with docker-compose up -d --build..." -ForegroundColor Yellow

docker-compose up -d --build 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n=== All services started successfully ===" -ForegroundColor Green
    Write-Host "`nRunning containers:" -ForegroundColor Cyan
    docker-compose ps --format "table {{.Name}}\t{{.Status}}" 2>&1
} else {
    Write-Host "`n=== Error starting services ===" -ForegroundColor Red
    Write-Host "Exit code: $LASTEXITCODE" -ForegroundColor Red
    exit 1
}
