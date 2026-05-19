# Aeternova - ZeroClaw Agent Container
# 基于 Python 的轻量级智能体容器

FROM python:3.11-slim

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    git \
    sqlite3 \
    libsqlite3-dev \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 创建工作目录
WORKDIR /app

# 安装 Python 依赖
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# 创建目录结构
RUN mkdir -p /data/memory \
             /data/skills \
             /data/logs \
             /workspace/projects \
             /workspace/temp

# 复制应用代码
COPY agent_runtime.py /app/agent_runtime.py
COPY config.toml /app/config.toml

# 环境变量
ENV AGENT_WORKSPACE=/workspace
ENV AGENT_MEMORY=/data/memory
ENV AGENT_SKILLS=/data/skills
ENV PYTHONUNBUFFERED=1

# 暴露端口
EXPOSE 8080 9090

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# 启动命令
CMD ["python", "agent_runtime.py"]
