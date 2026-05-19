#!/bin/bash
# ================================================================================
# Aeternova - Full Test Automation Script
# Full Test Automation: Docker -> Install Deps -> Run Tests
# ================================================================================

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ================================================================================
# Parse arguments
# ================================================================================
SKIP_DOCKER_CHECK=false
SKIP_TESTS=false
TEST_FILTER=""
VERBOSE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-docker-check)
            SKIP_DOCKER_CHECK=true
            shift
            ;;
        --skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        --test-filter)
            TEST_FILTER="$2"
            shift 2
            ;;
        --verbose)
            VERBOSE=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# ================================================================================
# Helper functions
# ================================================================================
write_step() {
    local message="$1"
    local color="${2:-$CYAN}"
    echo ""
    echo "${color}========================================${NC}"
    echo "${color} $message${NC}"
    echo "${color}========================================${NC}"
    echo ""
}

write_info() {
    echo -e "${CYAN}[INFO] $1${NC}"
}

write_success() {
    echo -e "${GREEN}[OK] $1${NC}"
}

write_warning() {
    echo -e "${YELLOW}[WARN] $1${NC}"
}

write_error() {
    echo -e "${RED}[ERROR] $1${NC}"
}

# ================================================================================
# Main Script
# ================================================================================

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

write_step "Aeternova Full Test Automation" "$CYAN"

# Step 1: Check Docker
write_step "Step 1: Check Docker Environment" "$YELLOW"

if [ "$SKIP_DOCKER_CHECK" = false ]; then
    write_info "Checking if Docker is installed..."
    
    if ! command -v docker &> /dev/null; then
        write_error "Docker not found. Please install Docker Desktop first."
        write_info "Download: https://www.docker.com/products/docker-desktop"
        exit 1
    fi
    
    write_success "Docker is installed"
    
    write_info "Checking if Docker is running..."
    if ! docker version --format "{{.Server.Version}}" &> /dev/null; then
        write_error "Docker is not running. Please start Docker Desktop."
        exit 1
    fi
    write_success "Docker is running"
fi

# Step 2: Check project directory
write_step "Step 2: Check Project Directory" "$YELLOW"

write_info "Project directory: $PROJECT_DIR"

# Check for required files
required_files=(
    "docker-compose.test.yml"
    ".env.test"
    "backend/pyproject.toml"
)

all_files_exist=true
for file in "${required_files[@]}"; do
    if [ ! -f "$PROJECT_DIR/$file" ]; then
        write_error "Required file not found: $file"
        all_files_exist=false
    fi
done

if [ "$all_files_exist" = false ]; then
    write_error "Missing required files. Please ensure you are in the correct directory."
    exit 1
fi

write_success "All required files are ready"

# Step 3: Create necessary directories
write_step "Step 3: Create Directories" "$YELLOW"

directories=("logs" "uploads" "data" "backups")
for dir in "${directories[@]}"; do
    dir_path="$PROJECT_DIR/$dir"
    if [ ! -d "$dir_path" ]; then
        mkdir -p "$dir_path"
        write_success "Created directory: $dir"
    else
        write_info "Directory exists: $dir"
    fi
done

# Step 4: Start test environment
write_step "Step 4: Start Test Environment" "$YELLOW"

write_info "Starting Docker services (this may take several minutes)..."

docker compose -f docker-compose.test.yml --env-file .env.test up -d
if [ $? -ne 0 ]; then
    write_error "Failed to start test environment"
    write_info "Attempting to get more details..."
    
    write_info "Checking docker compose config validation:"
    docker compose -f docker-compose.test.yml config
    
    write_info "Attempting to start with verbose output:"
    docker compose -f docker-compose.test.yml --env-file .env.test up -d
    
    exit 1
fi

write_success "Docker services start command executed"

# Step 5: Wait for health checks
write_step "Step 5: Wait for Services" "$YELLOW"

max_attempts=60
attempt=0
all_healthy=false

write_info "Waiting for all services to be ready (max 5 minutes)..."

while [ $attempt -lt $max_attempts ] && [ "$all_healthy" = false ]; do
    attempt=$((attempt + 1))
    
    output=$(docker compose -f docker-compose.test.yml ps --format json 2>&1)
    
    if [ -z "$output" ]; then
        sleep 5
        continue
    fi
    
    # Parse JSON and check container health using jq
    all_healthy=true
    container_count=0
    
    while IFS= read -r line; do
        state=$(echo "$line" | jq -r '.State' 2>/dev/null)
        if [ -n "$state" ]; then
            container_count=$((container_count + 1))
            if [ "$state" = "running" ] || [ "$state" = "healthy" ]; then
                : # Healthy
            else
                all_healthy=false
            fi
        fi
    done < <(echo "$output" | jq -c '.[]' 2>/dev/null)
    
    if [ $container_count -eq 0 ]; then
        all_healthy=false
        sleep 5
        continue
    fi
    
    if [ "$all_healthy" = false ]; then
        sleep 5
    fi
done

echo ""
echo -e "${CYAN}Service Status:${NC}"
docker compose -f docker-compose.test.yml ps

if [ "$all_healthy" = true ]; then
    write_success "All services are ready!"
else
    write_warning "Some services may not be ready. Please check the logs."
fi

# Step 6: Check Python environment
write_step "Step 6: Check Python Environment" "$YELLOW"

write_info "Checking Python version..."

if ! command -v python &> /dev/null; then
    write_error "Python not found. Please install Python 3.11+"
    write_info "Download: https://www.python.org/downloads/"
    exit 1
fi

python_version=$(python --version 2>&1)
write_success "Python is installed ($python_version)"

write_info "Checking Python package manager..."

if command -v poetry &> /dev/null; then
    write_success "Poetry is found"
    use_poetry=true
else
    write_info "Poetry not found, will use pip"
    use_poetry=false
fi

# Step 7: Create virtual environment and install dependencies
write_step "Step 8: Install Python Dependencies" "$YELLOW"

venv_path="$PROJECT_DIR/.venv"

if [ ! -d "$venv_path" ]; then
    write_info "Creating virtual environment..."
    python -m venv "$venv_path"
    if [ $? -ne 0 ]; then
        write_error "Failed to create virtual environment"
        exit 1
    fi
    write_success "Virtual environment created"
else
    write_info "Virtual environment exists"
fi

write_info "Activating virtual environment..."
source "$venv_path/bin/activate"
write_success "Virtual environment activated"

write_info "Installing dependencies..."

cd "$PROJECT_DIR/backend"

if [ "$use_poetry" = true ] && [ -f "pyproject.toml" ]; then
    write_info "Installing dependencies with Poetry..."
    poetry install --no-root
    if [ $? -ne 0 ]; then
        write_warning "Poetry install failed, trying pip..."
        use_poetry=false
    else
        write_success "Poetry dependencies installed"
    fi
fi

if [ "$use_poetry" = false ]; then
    write_info "Installing dependencies with pip..."
    
    required_packages=(
        "langgraph" "langchain" "langchain-core"
        "pydantic" "pydantic-settings" "httpx"
        "redis" "psycopg2-binary" "pymongo"
        "neo4j" "kafka-python" "minio"
        "clickhouse-driver" "elasticsearch" "python-dotenv"
        "pytest" "pytest-asyncio" "pytest-mock" "pytest-cov"
    )
    
    for pkg in "${required_packages[@]}"; do
        pip install "$pkg" &> /dev/null
        if [ $? -ne 0 ]; then
            write_warning "Installing $pkg may have failed"
        fi
    done
    
    write_success "pip dependencies installed"
fi

# Step 8: Run tests
if [ "$SKIP_TESTS" = false ]; then
    write_step "Step 9: Run Tests" "$YELLOW"
    
    test_args=("-v" "--tb=short")
    
    if [ -n "$TEST_FILTER" ]; then
        test_args+=("-k" "$TEST_FILTER")
    fi
    
    write_info "Running tests..."
    
    python -m pytest tests/ "${test_args[@]}"
    test_result=$?
    
    if [ $test_result -eq 0 ]; then
        write_success "All tests passed!"
    else
        write_warning "Some tests failed"
    fi
else
    write_warning "Skipping tests"
fi

# Step 10: Summary
write_step "Test Complete" "$GREEN"

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Test Environment is Ready${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

echo -e "${CYAN}Services:${NC}"
echo "  PostgreSQL:     localhost:5432"
echo "  Redis:          localhost:6379"
echo "  MongoDB:        localhost:27017"
echo "  Neo4j:          localhost:7474, 7687"
echo "  Milvus:         localhost:19530"
echo "  Kafka:          localhost:9092"
echo "  MinIO:          localhost:9002, 9003"
echo "  ClickHouse:     localhost:8123"
echo "  Elasticsearch:  localhost:9200"
echo ""

echo -e "${CYAN}Credentials:${NC}"
echo "  PostgreSQL:     test_user / test_password"
echo "  MongoDB:        test_user / test_password"
echo "  Neo4j:          neo4j / test_password"
echo "  MinIO:          minioadmin / minioadmin"
echo "  ClickHouse:     test_user / test_password"
echo ""

echo -e "${CYAN}Useful Commands:${NC}"
echo "  Check status:   docker compose -f docker-compose.test.yml ps"
echo "  View logs:      docker compose -f docker-compose.test.yml logs -f"
echo "  Stop env:       ./scripts/stop-test-env.ps1"
echo "  Run tests:      python -m pytest tests/ -v"
echo ""
