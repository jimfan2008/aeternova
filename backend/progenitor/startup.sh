#!/bin/bash

# Aeternova Hermes Agent Progenitor - 启动脚本

set -e

echo "=========================================="
echo "启祖数字员工 (Progenitor Hermes Agent)"
echo "=========================================="

# 检查环境变量
if [ -z "$AETERNOVA_HOME" ]; then
    AETERNOVA_HOME="/opt/aeternova"
fi

cd "$AETERNOVA_HOME"

# 1. 环境检测
echo "[1/6] 执行环境检测..."
python3 -c "
import platform
import psutil
import sys

print(f'操作系统: {platform.system()} {platform.release()}')
print(f'Python 版本: {platform.python_version()}')
print(f'CPU 核数: {psutil.cpu_count()}')
print(f'内存大小: {psutil.virtual_memory().total / (1024**3):.2f} GB')
print(f'可用磁盘: {psutil.disk_usage(\"/\").free / (1024**3):.2f} GB')

# 检查 Python 版本
if sys.version_info < (3, 9):
    print('ERROR: Python 版本必须 >= 3.9')
    sys.exit(1)
"

# 2. 依赖检查和安装
echo "[2/6] 检查和安装依赖..."
if [ -f "backend/requirements.txt" ]; then
    pip install -q -r backend/requirements.txt || {
        echo "WARNING: 某些依赖安装失败，继续..."
    }
fi

# 3. 数据库初始化
echo "[3/6] 初始化数据库..."

# 等待 PostgreSQL 就绪
echo "等待 PostgreSQL 就绪..."
max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if pg_isready -h ${POSTGRES_HOST:-localhost} -U ${POSTGRES_USER:-postgres} -p 5432 >/dev/null 2>&1; then
        echo "PostgreSQL 已就绪"
        break
    fi
    attempt=$((attempt + 1))
    sleep 1
done

if [ $attempt -eq $max_attempts ]; then
    echo "WARNING: PostgreSQL 连接超时"
fi

# 执行数据库迁移
if command -v alembic &> /dev/null; then
    cd backend
    alembic upgrade head || echo "WARNING: 数据库迁移失败"
    cd ..
fi

# 4. 配置初始化
echo "[4/6] 加载系统配置..."
python3 -c "
import json
with open('backend/config.json') as f:
    config = json.load(f)
print(f'系统名称: {config[\"system_name\"]}')
print(f'版本: {config[\"version\"]}')
print(f'环境: {config[\"environment\"]}')
"

# 5. 知识库初始化
echo "[5/6] 初始化知识库..."
# 可以在这里添加知识库初始化逻辑

# 6. 启动 Hermes Agent 服务
echo "[6/6] 启动 Hermes Agent 服务..."
python3 -m backend.progenitor.hermes_service
