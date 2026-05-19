# ================================================================================
# Aeternova - Full Test Automation Script
# Full Test Automation: Docker -> Install Deps -> Run Tests
# ================================================================================

param(
    [switch]$SkipDockerCheck,
    [switch]$SkipTests,
    [string]$TestFilter = "",
    [switch]$Verbose
)

# ================================================================================
# Helper functions
# ================================================================================
function Write-Step {
    param([string]$Message, [string]$Color = "Cyan")
    Write-Host ""
    Write-Host "========================================" -ForegroundColor $Color
    Write-Host " $Message" -ForegroundColor $Color
    Write-Host "========================================" -ForegroundColor $Color
    Write-Host ""
}

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message"
}

function Write-Success {
    param([string]$Message)
    Write-Host "[OK] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Test-CommandExists {
    param([string]$Command)
    try {
        $null = Get-Command $Command -ErrorAction Stop
        return $true
    } catch {
        return $false
    }
}

function Invoke-DockerCommand {
    param([string[]]$Arguments)
    $oldErrorAction = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    
    $logFile = Join-Path $PSScriptRoot "logs\docker-command.log"
    $logDir = Join-Path $PSScriptRoot "logs"
    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
    
    try {
        $exitCode = 0
        
        "=== Command: docker $($Arguments -join ' ') ===" | Out-File -FilePath $logFile -Append
        "=== Time: $(Get-Date) ===" | Out-File -FilePath $logFile -Append
        
        $output = & docker @Arguments 2>&1
        $exitCode = $LASTEXITCODE
        
        if ($output) {
            foreach ($line in $output) {
                Write-Host $line
                $line | Out-File -FilePath $logFile -Append
            }
        }
        
        "=== Exit Code: $exitCode ===" | Out-File -FilePath $logFile -Append
        "" | Out-File -FilePath $logFile -Append
        
        $ErrorActionPreference = $oldErrorAction
        return $exitCode
    } catch {
        $ErrorActionPreference = $oldErrorAction
        Write-Host $_.Exception.Message -ForegroundColor Red
        $_.Exception.Message | Out-File -FilePath $logFile -Append
        return 1
    }
}

# ================================================================================
# Main Script
# ================================================================================

$projectDir = $PSScriptRoot
Set-Location $projectDir

Write-Step "Aeternova Full Test Automation" "Cyan"

# Step 1: Check Docker
Write-Step "Step 1: Check Docker Environment" "Yellow"

if (-not $SkipDockerCheck) {
    Write-Info "Checking if Docker is installed..."
    
    if (-not (Test-CommandExists "docker")) {
        Write-Error "Docker not found. Please install Docker Desktop first."
        Write-Info "Download: https://www.docker.com/products/docker-desktop"
        exit 1
    }
    
    Write-Success "Docker is installed"
    
    Write-Info "Checking if Docker is running..."
    $exitCode = Invoke-DockerCommand @("version", "--format", "{{.Server.Version}}")
    if ($exitCode -ne 0) {
        Write-Error "Docker is not running. Please start Docker Desktop."
        exit 1
    }
    Write-Success "Docker is running"
}

# Step 2: Check project directory
Write-Step "Step 2: Check Project Directory" "Yellow"

Write-Info "Project directory: $projectDir"

$requiredFiles = @(
    "docker-compose.test.yml",
    ".env.test",
    "backend\pyproject.toml"
)

$allFilesExist = $true
foreach ($file in $requiredFiles) {
    $filePath = Join-Path $projectDir $file
    if (-not (Test-Path $filePath)) {
        Write-Error "Required file not found: $file"
        $allFilesExist = $false
    }
}

if (-not $allFilesExist) {
    Write-Error "Missing required files. Please ensure you are in the correct directory."
    exit 1
}

Write-Success "All required files are ready"

# Step 3: Create necessary directories
Write-Step "Step 3: Create Directories" "Yellow"

$directories = @("logs", "uploads", "data", "backups")
foreach ($dir in $directories) {
    $dirPath = Join-Path $projectDir $dir
    if (-not (Test-Path $dirPath)) {
        New-Item -ItemType Directory -Path $dirPath -Force | Out-Null
        Write-Success "Created directory: $dir"
    } else {
        Write-Info "Directory exists: $dir"
    }
}

# Step 4: Start test environment
Write-Step "Step 4: Start Test Environment" "Yellow"

$composeFiles = @(
    @{File = "docker-compose.test.yml"; Name = "Full (all services)"},
    @{File = "docker-compose.test.lite.yml"; Name = "Lite (core services only)"}
)

$startedWith = $null

foreach ($compose in $composeFiles) {
    Write-Info "Attempting: $($compose.Name)..."
    Write-Info "Using: $($compose.File)"
    
    $dockerArgs = @("compose", "-f", $compose.File, "--env-file", ".env.test", "up", "-d")
    $exitCode = Invoke-DockerCommand $dockerArgs
    
    if ($exitCode -eq 0) {
        $startedWith = $compose
        break
    }
    
    Write-Warning "Failed to start with $($compose.Name), trying next option..."
    Start-Sleep -Seconds 2
}

if (-not $startedWith) {
    Write-Error "Failed to start test environment with all available configurations"
    Write-Host ""
    Write-Host "Please check Docker logs and network connectivity" -ForegroundColor Yellow
    exit 1
}

Write-Success "Docker services started with: $($startedWith.Name)"
$global:COMPOSE_FILE = $startedWith.File

# Step 5: Wait for health checks
Write-Step "Step 5: Wait for Services" "Yellow"

$maxAttempts = 60
$attempt = 0
$allHealthy = $false

Write-Info "Waiting for all services to be ready (max 5 minutes)..."

while ($attempt -lt $maxAttempts -and -not $allHealthy) {
    $attempt++
    
    try {
        $oldErrorAction = $ErrorActionPreference
        $ErrorActionPreference = "SilentlyContinue"
        
        $output = & docker compose -f $global:COMPOSE_FILE ps --format json 2>&1
        $ErrorActionPreference = $oldErrorAction
        
        if ([string]::IsNullOrWhiteSpace($output)) {
            Start-Sleep -Seconds 5
            continue
        }
        
        $containers = $output | ConvertFrom-Json -ErrorAction SilentlyContinue
        
        if (-not $containers) {
            Start-Sleep -Seconds 5
            continue
        }
        
        $allHealthy = $true
        
        foreach ($container in $containers) {
            $name = $container.Name
            $state = $container.State
            
            if ($state -eq "running" -or $state -eq "healthy") {
            } elseif ($state -eq "starting") {
                $allHealthy = $false
            } else {
                $allHealthy = $false
            }
        }
        
        if (-not $allHealthy) {
            Start-Sleep -Seconds 5
        }
    } catch {
        Start-Sleep -Seconds 5
    }
}

Write-Host ""
Write-Host "Service Status:" -ForegroundColor Cyan
Invoke-DockerCommand @("compose", "-f", $global:COMPOSE_FILE, "ps")

if ($allHealthy) {
    Write-Success "All services are ready!"
} else {
    Write-Warning "Some services may not be ready. Please check the logs."
}

# Step 6: Check Python environment
Write-Step "Step 6: Check Python Environment" "Yellow"

Write-Info "Checking Python version..."

if (-not (Test-CommandExists "python")) {
    Write-Error "Python not found. Please install Python 3.11+"
    Write-Info "Download: https://www.python.org/downloads/"
    exit 1
}

$pythonVersion = python --version 2>&1
Write-Success "Python is installed ($pythonVersion)"

Write-Info "Checking Python package manager..."

$usePoetry = Test-CommandExists "poetry"

if ($usePoetry) {
    Write-Success "Poetry is found"
} else {
    Write-Info "Poetry not found, will use pip"
}

# Step 7: Create virtual environment and install dependencies
Write-Step "Step 7: Install Python Dependencies" "Yellow"

$venvPath = Join-Path $projectDir ".venv"
$venvActivated = $false

if (-not (Test-Path $venvPath)) {
    Write-Info "Creating virtual environment..."
    python -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to create virtual environment"
        exit 1
    }
    Write-Success "Virtual environment created"
} else {
    Write-Info "Virtual environment exists"
}

Write-Info "Activating virtual environment..."
$activateScript = Join-Path $venvPath "Scripts\Activate.ps1"
if (Test-Path $activateScript) {
    . $activateScript
    $venvActivated = $true
    Write-Success "Virtual environment activated"
} else {
    Write-Warning "Unable to activate virtual environment, using global Python"
}

Write-Info "Installing dependencies..."

$backendDir = Join-Path $projectDir "backend"
Push-Location $backendDir

try {
    if ($usePoetry -and (Test-Path "pyproject.toml")) {
        Write-Info "Installing dependencies with Poetry..."
        poetry install --no-root
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Poetry install failed, trying pip..."
            $usePoetry = $false
        } else {
            Write-Success "Poetry dependencies installed"
        }
    }
    
    if (-not $usePoetry) {
        Write-Info "Installing dependencies with pip..."
        
        $requiredPackages = @(
            "langgraph", "langchain", "langchain-core",
            "pydantic", "pydantic-settings", "httpx",
            "redis", "psycopg2-binary", "pymongo",
            "neo4j", "kafka-python", "minio",
            "clickhouse-driver", "elasticsearch", "python-dotenv",
            "pytest", "pytest-asyncio", "pytest-mock", "pytest-cov"
        )
        
        foreach ($pkg in $requiredPackages) {
            pip install $pkg 2>&1 | Out-Null
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "Installing $pkg may have failed"
            }
        }
        
        Write-Success "pip dependencies installed"
    }
} finally {
    Pop-Location
}

# Step 8: Run tests
if (-not $SkipTests) {
    Write-Step "Step 8: Run Tests" "Yellow"
    
    $testArgs = @("-v", "--tb=short")
    
    if ($TestFilter) {
        $testArgs += "-k", $TestFilter
    }
    
    Write-Info "Running tests..."
    
    $testResult = python -m pytest tests/ @testArgs
    
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All tests passed!"
    } else {
        Write-Warning "Some tests failed"
    }
} else {
    Write-Warning "Skipping tests"
}

# Step 9: Summary
Write-Step "Test Complete" "Green"

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Test Environment is Ready" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

Write-Host "Services:" -ForegroundColor Cyan
Write-Host "  PostgreSQL:     localhost:5432"
Write-Host "  Redis:          localhost:6379"
Write-Host "  MongoDB:        localhost:27017"
Write-Host "  Neo4j:          localhost:7474, 7687"
Write-Host "  Milvus:         localhost:19530"
Write-Host "  Kafka:          localhost:9092"
Write-Host "  MinIO:          localhost:9002, 9003"
Write-Host "  ClickHouse:     localhost:8123"
Write-Host "  Elasticsearch:  localhost:9200"
Write-Host ""

Write-Host "Credentials:" -ForegroundColor Cyan
Write-Host "  PostgreSQL:     test_user / test_password"
Write-Host "  MongoDB:        test_user / test_password"
Write-Host "  Neo4j:          neo4j / test_password"
Write-Host "  MinIO:          minioadmin / minioadmin"
Write-Host "  ClickHouse:     test_user / test_password"
Write-Host ""

Write-Host "Useful Commands:" -ForegroundColor Cyan
Write-Host "  Check status:   docker compose -f $($global:COMPOSE_FILE) ps"
Write-Host "  View logs:    docker compose -f $($global:COMPOSE_FILE) logs -f"
Write-Host "  Stop env:     .\scripts\stop-test-env.ps1"
Write-Host "  Run tests:    python -m pytest tests/ -v"
Write-Host ""
