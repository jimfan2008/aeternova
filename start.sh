#!/usr/bin/env bash
# ================================================================================
# Aeternova 一键启动脚本
# 用法: ./start.sh [选项]
#   --dev        开发模式（Docker基础设施 + 本地后端/前端）
#   --prod       生产模式（Docker Compose全栈启动）
#   --stop       停止所有服务
#   --status     查看服务状态
#   --logs       查看实时日志
#   --reset      重置所有数据（危险！）
# ================================================================================

set -eo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"

log_info()  { echo -e "${BLUE}[INFO]${NC} $*"; }
log_ok()    { echo -e "${GREEN}[OK]${NC} $*"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC} $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }
log_step()  { echo -e "${CYAN}==>${NC} $*"; }

check_command() { command -v "$1" &>/dev/null; }

wait_for_port() {
    local name="$1" port="$2" max_wait="${3:-30}"
    local i=0
    while ! python -c "import socket; s=socket.socket(); s.settimeout(1); s.connect(('localhost',$port)); s.close()" 2>/dev/null; do
        i=$((i + 1))
        if [ $i -ge $max_wait ]; then
            return 1
        fi
        sleep 1
    done
    return 0
}

DOCKER_AVAILABLE=false
check_docker() {
    if check_command docker && docker info &>/dev/null; then
        DOCKER_AVAILABLE=true
        return 0
    fi
    DOCKER_AVAILABLE=false
    return 1
}

start_infra_docker() {
    log_step "启动基础设施（Docker）..."

    local services=("postgres" "redis" "mongo" "neo4j" "milvus-standalone" "kafka" "minio")
    local started=()
    local failed=()

    for svc in "${services[@]}"; do
        docker compose -f "$PROJECT_DIR/docker-compose.yml" up -d "$svc" 2>/dev/null
        if [ $? -eq 0 ]; then
            started+=("$svc")
        else
            failed+=("$svc")
        fi
    done

    if [ ${#started[@]} -gt 0 ]; then
        log_ok "已启动: ${started[*]}"
    fi
    if [ ${#failed[@]} -gt 0 ]; then
        log_warn "启动失败: ${failed[*]}"
    fi

    log_step "等待基础设施就绪..."

    local pg_ok=false redis_ok=false neo4j_ok=false milvus_ok=false

    if wait_for_port "PostgreSQL" 5432 30; then
        pg_ok=true
        log_ok "PostgreSQL 就绪 (localhost:5432)"
    else
        log_warn "PostgreSQL 未就绪 (localhost:5432)"
    fi

    if wait_for_port "Redis" 6379 15; then
        redis_ok=true
        log_ok "Redis 就绪 (localhost:6379)"
    else
        log_warn "Redis 未就绪 (localhost:6379)"
    fi

    if wait_for_port "Neo4j" 7687 30; then
        neo4j_ok=true
        log_ok "Neo4j 就绪 (localhost:7687)"
    else
        log_warn "Neo4j 未就绪 (localhost:7687)"
    fi

    if wait_for_port "Milvus" 19530 30; then
        milvus_ok=true
        log_ok "Milvus 就绪 (localhost:19530)"
    else
        log_warn "Milvus 未就绪 (localhost:19530)"
    fi
}

setup_dev_env() {
    if [ -f "$PROJECT_DIR/.env.dev" ]; then
        set -a
        source "$PROJECT_DIR/.env.dev"
        set +a
        log_ok "已加载 .env.dev 开发环境配置"
    elif [ -f "$PROJECT_DIR/.env" ]; then
        set -a
        source "$PROJECT_DIR/.env"
        set +a
        log_ok "已加载 .env 环境配置"
    else
        log_warn "未找到 .env.dev 或 .env，使用默认配置"
    fi

    export POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
    export POSTGRES_PORT="${POSTGRES_PORT:-5432}"
    export POSTGRES_USER="${POSTGRES_USER:-postgres}"
    export POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-postgres}"
    export POSTGRES_DB="${POSTGRES_DB:-aeternova}"
    export PG_DSN="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}"
    export REDIS_URL="${REDIS_URL:-redis://localhost:6379/0}"
    export NEO4J_URI="${NEO4J_URI:-bolt://localhost:7687}"
    export NEO4J_USER="${NEO4J_USER:-neo4j}"
    export NEO4J_PASSWORD="${NEO4J_PASSWORD:-aeternova}"
    export MILVUS_HOST="${MILVUS_HOST:-localhost}"
    export MILVUS_PORT="${MILVUS_PORT:-19530}"
    export KAFKA_BOOTSTRAP_SERVERS="${KAFKA_BOOTSTRAP_SERVERS:-localhost:9092}"
    export ENVIRONMENT="${ENVIRONMENT:-development}"
    export DEBUG="${DEBUG:-true}"
    export PYTHONPATH="$BACKEND_DIR"
}

start_dev() {
    log_step "===== Aeternova 开发模式启动 ====="
    echo ""

    if ! check_command python; then
        log_error "Python 3.11+ 未安装"
        exit 1
    fi
    log_ok "Python: $(python --version)"

    if ! check_command node; then
        log_error "Node.js 18+ 未安装"
        exit 1
    fi
    log_ok "Node.js: $(node --version)"

    mkdir -p "$PROJECT_DIR/logs"

    # 1. 启动Docker基础设施
    if check_docker; then
        start_infra_docker
    else
        log_warn "Docker未安装或未运行，跳过基础设施启动"
        log_info "将尝试连接 localhost 上的已有数据库服务"
    fi

    # 2. 加载开发环境变量（确保HOST是localhost）
    setup_dev_env

    # 3. 安装Python依赖
    log_step "检查Python依赖..."
    if ! python -c "import langgraph" 2>/dev/null; then
        log_step "安装核心Python依赖..."
        pip install -q langgraph langchain langchain-core langchain-openai 2>/dev/null && log_ok "核心依赖安装完成" || log_warn "部分依赖安装失败"
    else
        log_ok "Python核心依赖已就绪"
    fi
    if ! python -c "import fastapi" 2>/dev/null; then
        pip install -q fastapi uvicorn pydantic pydantic-settings 2>/dev/null && log_ok "Web框架依赖安装完成" || true
    fi
    if ! python -c "import sqlalchemy" 2>/dev/null; then
        pip install -q sqlalchemy asyncpg psycopg2-binary 2>/dev/null && log_ok "数据库依赖安装完成" || true
    fi
    for mod in redis neo4j pymilvus; do
        if ! python -c "import $mod" 2>/dev/null; then
            pip install -q $mod 2>/dev/null || true
        fi
    done

    # 4. 运行数据库迁移
    log_step "运行数据库迁移..."
    if [ -f "$PROJECT_DIR/alembic.ini" ]; then
        if (cd "$PROJECT_DIR" && python -m alembic upgrade head 2>/dev/null); then
            log_ok "数据库迁移完成"
        else
            log_warn "数据库迁移失败（PG可能未就绪，系统将以内存模式运行知识服务）"
        fi
    fi

    # 5. 启动后端
    log_step "启动后端服务 (http://localhost:39000)..."
    cd "$PROJECT_DIR"
    nohup python -m uvicorn backend.main:app --host 0.0.0.0 --port 39000 --reload >"$PROJECT_DIR/logs/backend.log" 2>&1 &
    BACKEND_PID=$!
    echo "$BACKEND_PID" > "$PROJECT_DIR/.backend.pid"
    log_ok "后端PID: $BACKEND_PID"

    # 6. 安装前端依赖
    log_step "检查前端依赖..."
    if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
        log_step "安装前端依赖..."
        if (cd "$FRONTEND_DIR" && npm install 2>/dev/null); then
            log_ok "前端依赖安装完成"
        else
            log_warn "前端依赖安装失败"
        fi
    else
        log_ok "前端依赖已就绪"
    fi

    # 7. 启动前端
    log_step "启动前端开发服务 (http://localhost:3000)..."
    cd "$FRONTEND_DIR"
    nohup npm run dev >"$PROJECT_DIR/logs/frontend.log" 2>&1 &
    FRONTEND_PID=$!
    echo "$FRONTEND_PID" > "$PROJECT_DIR/.frontend.pid"
    log_ok "前端PID: $FRONTEND_PID"

    cd "$PROJECT_DIR"

    # 8. 等待服务就绪
    echo ""
    log_step "等待服务就绪..."
    sleep 5

    if curl -s --connect-timeout 3 http://localhost:39000/health &>/dev/null; then
        log_ok "后端服务已就绪"
    else
        log_warn "后端服务启动中... 请稍后访问 http://localhost:39000/health 确认"
    fi

    if curl -s --connect-timeout 3 http://localhost:3000 &>/dev/null; then
        log_ok "前端服务已就绪"
    else
        log_warn "前端服务启动中... 请稍后访问 http://localhost:3000 确认"
    fi

    # 9. 触发始祖数字员工冷启动
    sleep 2
    log_step "触发始祖数字员工冷启动..."
    if curl -s --connect-timeout 5 -X POST http://localhost:39000/api/v1/progenitor/bootstrap &>/dev/null; then
        log_ok "始祖数字员工冷启动已触发"
    else
        log_info "始祖数字员工冷启动可待后端就绪后手动触发: curl -X POST http://localhost:39000/api/v1/progenitor/bootstrap"
    fi

    # 10. 显示摘要
    echo ""
    echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║            Aeternova | 恒衍 系统已启动                     ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║  前端对话框:  http://localhost:3000                        ║${NC}"
    echo -e "${GREEN}║  后端API:     http://localhost:39000                        ║${NC}"
    echo -e "${GREEN}║  健康检查:    http://localhost:39000/health                 ║${NC}"
    echo -e "${GREEN}║  API文档:     http://localhost:39000/docs                   ║${NC}"
    echo -e "${GREEN}║  Neo4j浏览器: http://localhost:7474                        ║${NC}"
    echo -e "${GREEN}║  MinIO控制台: http://localhost:9001                        ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║  停止服务:    ./start.sh --stop                           ║${NC}"
    echo -e "${GREEN}║  查看状态:    ./start.sh --status                         ║${NC}"
    echo -e "${GREEN}║  查看日志:    ./start.sh --logs                           ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    log_info "服务已在后台运行，使用 ./start.sh --stop 停止"
}

start_prod() {
    log_step "===== Aeternova 生产模式启动 ====="
    echo ""

    if ! check_docker; then
        log_error "Docker未安装或未运行，生产模式需要Docker"
        exit 1
    fi

    if [ ! -f "$PROJECT_DIR/.env" ]; then
        if [ -f "$PROJECT_DIR/.env.example" ]; then
            cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
            log_warn "已从 .env.example 创建 .env，请修改生产配置后重新启动"
            exit 1
        fi
    fi

    log_step "构建并启动所有服务（Docker Compose）..."
    docker compose -f "$PROJECT_DIR/docker-compose.yml" up -d --build --wait --wait-timeout 300

    echo ""
    log_ok "所有服务已启动"
    echo ""
    echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║            Aeternova | 恒衍 系统已启动(生产模式)           ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║  前端对话框:  http://localhost:18080                        ║${NC}"
    echo -e "${GREEN}║  后端API:     http://localhost:39000/api                    ║${NC}"
    echo -e "${GREEN}║  健康检查:    http://localhost:39000/health                 ║${NC}"
    echo -e "${GREEN}║  Neo4j浏览器: http://localhost:7474                        ║${NC}"
    echo -e "${GREEN}║  MinIO控制台: http://localhost:9001                        ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║  停止服务:    ./start.sh --stop                           ║${NC}"
    echo -e "${GREEN}║  查看日志:    docker compose logs -f                      ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
}

stop_services() {
    log_step "停止 Aeternova 服务..."

    if [ -f "$PROJECT_DIR/.backend.pid" ]; then
        PID=$(cat "$PROJECT_DIR/.backend.pid" 2>/dev/null || echo "")
        if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
            kill "$PID" 2>/dev/null && log_ok "后端已停止(PID: $PID)" || true
        fi
        rm -f "$PROJECT_DIR/.backend.pid"
    fi

    if [ -f "$PROJECT_DIR/.frontend.pid" ]; then
        PID=$(cat "$PROJECT_DIR/.frontend.pid" 2>/dev/null || echo "")
        if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
            kill "$PID" 2>/dev/null && log_ok "前端已停止(PID: $PID)" || true
        fi
        rm -f "$PROJECT_DIR/.frontend.pid"
    fi

    pkill -f "uvicorn backend.main:app" 2>/dev/null || true
    pkill -f "vite" 2>/dev/null || true

    if check_docker; then
        docker compose -f "$PROJECT_DIR/docker-compose.yml" down --remove-orphans 2>/dev/null && log_ok "Docker服务已停止" || true
    fi

    log_ok "所有服务已停止"
}

show_status() {
    echo -e "${CYAN}===== Aeternova 服务状态 =====${NC}"
    echo ""

    if [ -f "$PROJECT_DIR/.backend.pid" ]; then
        PID=$(cat "$PROJECT_DIR/.backend.pid" 2>/dev/null || echo "")
        if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
            log_ok "后端运行中 (PID: $PID)"
        else
            log_warn "后端未运行"
        fi
    else
        log_warn "后端未运行"
    fi

    if [ -f "$PROJECT_DIR/.frontend.pid" ]; then
        PID=$(cat "$PROJECT_DIR/.frontend.pid" 2>/dev/null || echo "")
        if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
            log_ok "前端运行中 (PID: $PID)"
        else
            log_warn "前端未运行"
        fi
    else
        log_warn "前端未运行"
    fi

    if curl -s --connect-timeout 2 http://localhost:39000/health &>/dev/null; then
        log_ok "后端HTTP就绪 (http://localhost:39000)"
    else
        log_warn "后端HTTP未响应"
    fi

    if curl -s --connect-timeout 2 http://localhost:3000 &>/dev/null; then
        log_ok "前端HTTP就绪 (http://localhost:3000)"
    else
        log_warn "前端HTTP未响应"
    fi

    if check_docker; then
        echo ""
        echo -e "${CYAN}===== Docker 容器状态 =====${NC}"
        docker compose -f "$PROJECT_DIR/docker-compose.yml" ps 2>/dev/null || true
    fi
}

show_logs() {
    log_step "显示日志..."
    if [ -f "$PROJECT_DIR/logs/backend.log" ]; then
        echo -e "${BLUE}=== 后端日志（最近50行）===${NC}"
        tail -50 "$PROJECT_DIR/logs/backend.log"
    fi
    if [ -f "$PROJECT_DIR/logs/frontend.log" ]; then
        echo ""
        echo -e "${BLUE}=== 前端日志（最近50行）===${NC}"
        tail -50 "$PROJECT_DIR/logs/frontend.log"
    fi
    echo ""
    log_info "跟踪实时日志: tail -f $PROJECT_DIR/logs/backend.log"
}

reset_data() {
    log_error "⚠️  这将删除所有数据！"
    read -rp "确认重置？输入 YES 继续: " confirm
    if [ "$confirm" != "YES" ]; then
        log_info "已取消"
        exit 0
    fi

    stop_services
    log_step "删除所有数据..."
    if check_docker; then
        docker compose -f "$PROJECT_DIR/docker-compose.yml" down -v --remove-orphans 2>/dev/null
    fi
    rm -rf "$PROJECT_DIR/logs" "$PROJECT_DIR/uploads" "$PROJECT_DIR/.backend.pid" "$PROJECT_DIR/.frontend.pid"
    log_ok "所有数据已重置"
}

mkdir -p "$PROJECT_DIR/logs"

case "${1:---dev}" in
    --dev)    start_dev ;;
    --prod)   start_prod ;;
    --stop)   stop_services ;;
    --status) show_status ;;
    --logs)   show_logs ;;
    --reset)  reset_data ;;
    *)
        echo "用法: $0 [--dev|--prod|--stop|--status|--logs|--reset]"
        exit 1
        ;;
esac
