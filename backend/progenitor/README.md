# 始祖数字员工 (Progenitor Agent) - 系统冷启动文档

## 概述

始祖数字员工是 Aeternova AI 原生企业管理系统的**系统冷启动唯一入口**，负责以下核心职责：

- ✅ 系统环境检测
- ✅ 依赖自动安装
- ✅ 数据库初始化
- ✅ 系统配置加载
- ✅ 知识库初始化
- ✅ 引导创建其他 AI 数字员工
- ✅ 自动扫描和对接 Hermes Agent

## 架构设计

### 核心架构

```
┌─────────────────────────────────────────────────────────┐
│          Aeternova Progenitor Hermes Agent              │
├─────────────────────────────────────────────────────────┤
│  Frontend (Vue 3)          Backend (FastAPI + LangGraph) │
│  ┌──────────────────┐      ┌──────────────────────────┐ │
│  │ 冷启动前端界面     │      │  Hermes Agent 服务       │ │
│  │ • 进度展示        │◄────►│  • 启动流程编排          │ │
│  │ • 日志流式        │      │  • 环境检测              │ │
│  │ • 状态监控        │      │  • 依赖管理              │ │
│  │ • 错误提示        │      │  • Agent 发现            │ │
│  └──────────────────┘      └──────────────────────────┘ │
│                                     ▲                    │
│  WebSocket / Server-Sent Events    │                    │
│                                     │                    │
│                            ┌────────▼────────┐           │
│                            │  LangGraph 状态图 │           │
│                            │  • 6 个阶段      │           │
│                            │  • LLM 条件路由  │           │
│                            │  • 异常处理      │           │
│                            └─────────────────┘           │
└─────────────────────────────────────────────────────────┘
          ▼                      ▼                    ▼
    ┌─────────────┐      ┌──────────────┐    ┌────────────┐
    │   PostgreSQL │      │   Milvus      │    │   Neo4j    │
    │  关系数据库   │      │  向量数据库    │    │  知识图谱  │
    └─────────────┘      └──────────────┘    └────────────┘
```

### 冷启动流程

```
环境检测
   ↓
依赖安装
   ↓
数据库初始化 (PostgreSQL, Milvus, Neo4j)
   ↓
配置初始化
   ↓
知识库初始化
   ↓
AI 员工创建引导 (自动扫描 Hermes Agent)
   ↓
系统就绪 ✓
```

## 快速开始

### 前置条件

- Python 3.9+
- Docker & Docker Compose
- 4GB+ RAM
- 20GB+ 可用磁盘空间

### 方式 1：Docker Compose（推荐）

```bash
# 1. 克隆项目
git clone https://github.com/aeternova-ai/aeternova.git
cd aeternova

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件设置数据库密码等

# 3. 启动所有服务
docker-compose -f docker-compose.progenitor.yml up -d

# 4. 访问启动页面
# 前端: http://localhost:3000/startup
# 后端: http://localhost:8000/docs

# 5. 检查服务健康状态
docker-compose -f docker-compose.progenitor.yml ps

# 6. 查看日志
docker-compose -f docker-compose.progenitor.yml logs -f aeternova-backend
```

### 方式 2：本地开发环境

```bash
# 1. 安装 Python 依赖
cd backend
pip install -r requirements.txt

# 2. 确保数据库服务运行中
# PostgreSQL, Redis, Milvus, Neo4j 需要提前启动

# 3. 运行后端服务
python -m backend.progenitor.hermes_service

# 4. 在另一个终端启动前端
cd frontend
npm install
npm run dev

# 5. 访问 http://localhost:5173/startup
```

### 方式 3：直接启动 Python 脚本

```bash
# 同步模式（阻塞等待完成）
python -m backend.progenitor.progenitor_agent

# 或通过 Hermes 服务接口
python -m backend.progenitor.hermes_service
```

## API 接口

### HTTP API

#### 1. 触发冷启动

```http
POST /api/v1/startup
Content-Type: application/json

{
  "config": {
    "project_root": ".",
    "environment": "production"
  },
  "async_mode": false
}

Response:
{
  "request_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "completed",
  "message": "冷启动完成",
  "result": {
    "success": true,
    "message": "系统冷启动完成，所有模块就绪",
    "phase": "ready",
    "logs": [...],
    "errors": [],
    "environment": {...}
  }
}
```

#### 2. 查询启动状态

```http
GET /api/v1/startup/{request_id}/status

Response:
{
  "request_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "completed",
  "start_time": "2024-05-19T10:00:00Z",
  "agent_status": {...},
  "result": {...}
}
```

#### 3. 健康检查

```http
GET /api/v1/health

Response:
{
  "status": "healthy",
  "service": "progenitor-hermes-agent",
  "timestamp": "2024-05-19T10:00:00Z"
}
```

#### 4. 系统指标

```http
GET /api/v1/metrics

Response:
{
  "active_connections": 5,
  "active_tasks": 2,
  "completed_tasks": 10,
  "failed_tasks": 0
}
```

### WebSocket API

```javascript
// 建立 WebSocket 连接
const ws = new WebSocket('ws://localhost:8000/ws/client-001')

// 发送启动请求
ws.send(JSON.stringify({
  message_id: 'startup-001',
  message_type: 'startup_request',
  timestamp: new Date().toISOString(),
  payload: {
    config: { environment: 'production' }
  }
}))

// 接收进度更新
ws.onmessage = (event) => {
  const message = JSON.parse(event.data)
  console.log(message.payload)
}
```

### MCP 协议

```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "method": "agent/startup",
  "params": {
    "request_id": "req-001",
    "config": { "environment": "production" }
  }
}
```

## 配置文件

### 系统配置 (`backend/config.json`)

```json
{
  "system_name": "Aeternova",
  "version": "1.0.0",
  "environment": "production",
  "database": {
    "postgresql": {
      "host": "localhost",
      "port": 5432,
      "user": "aeternova",
      "password": "aeternova_password",
      "database": "aeternova_db"
    },
    "mongodb": {...},
    "redis": {...}
  },
  "knowledge_base": {
    "milvus": {...},
    "neo4j": {...}
  },
  "ai_model": {
    "primary": {
      "provider": "openai",
      "model": "gpt-4o"
    },
    "backup": {
      "provider": "anthropic",
      "model": "claude-3.5-sonnet"
    }
  }
}
```

### 环境变量 (`.env`)

```bash
# 数据库
POSTGRES_USER=aeternova
POSTGRES_PASSWORD=aeternova_password
POSTGRES_DB=aeternova_db

# Redis
REDIS_PASSWORD=redis_password

# Neo4j
NEO4J_PASSWORD=neo4j_password

# MinIO
MINIO_USER=minioadmin
MINIO_PASSWORD=minioadmin

# AI 模型
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# 系统
AETERNOVA_HOME=/opt/aeternova
ENVIRONMENT=production
```

## 前端使用指南

### ProgenitorStartup 组件

主要组件位置：`frontend/src/pages/ProgenitorStartup.vue`

#### 功能特性

1. **实时进度展示**
   - 6 阶段流程显示
   - 百分比进度条
   - 阶段详情展开

2. **日志流式输出**
   - 彩色日志级别
   - 自动滚动
   - 日志查询过滤

3. **环境监控**
   - 系统信息展示
   - 依赖检查结果
   - 外部服务连接状态

4. **错误处理**
   - 详细错误信息
   - 错误恢复建议
   - 重试机制

#### 使用示例

```vue
<template>
  <ProgenitorStartup />
</template>

<script setup lang="ts">
import ProgenitorStartup from '@/pages/ProgenitorStartup.vue'
</script>
```

## Agent 自动发现

### 本地 Agent 扫描

```python
from backend.progenitor import LocalAgentScanner

scanner = LocalAgentScanner()
agents = await scanner.discover_local_agents()
```

### 远程 Agent 发现

```python
from backend.progenitor import RemoteAgentDiscoverer

discoverer = RemoteAgentDiscoverer(
    registry_urls=["http://agent-registry:8000/api/v1/agents"]
)
agents = await discoverer.discover_remote_agents()
```

### Agent 管理

```python
from backend.progenitor import HermesAgentManager

manager = HermesAgentManager()

# 扫描所有 Agent
all_agents = await manager.scan_all_agents()

# 连接到 Agent
connection = await manager.connect_agent(agent_metadata)

# 调用 Agent 工具
result = await manager.call_agent_tool(agent_id, "tool_name", params)

# 导出 Agent 信息
info = await manager.export_agent_info(agent_id, format="json")
```

## 故障排除

### 常见问题

#### Q1: "PostgreSQL 连接超时"

**解决方案：**
```bash
# 检查 PostgreSQL 状态
docker-compose ps postgres

# 查看 PostgreSQL 日志
docker-compose logs postgres

# 重启 PostgreSQL
docker-compose restart postgres
```

#### Q2: "Milvus 初始化失败"

**解决方案：**
```bash
# 确保 etcd 和 MinIO 已启动
docker-compose ps etcd minio

# 清理 Milvus 数据
docker-compose rm -v milvus

# 重新启动 Milvus
docker-compose up -d milvus
```

#### Q3: "依赖安装失败"

**解决方案：**
```bash
# 手动安装依赖
pip install -r backend/requirements.txt --upgrade

# 查看详细错误
pip install -r backend/requirements.txt -v

# 尝试使用清华源
pip install -r backend/requirements.txt -i https://pypi.tsinghua.edu.cn/simple
```

#### Q4: "WebSocket 连接失败"

**解决方案：**
```bash
# 检查后端服务运行状态
curl http://localhost:8000/api/v1/health

# 检查防火墙设置
sudo ufw allow 8000

# 查看后端日志
docker-compose logs aeternova-backend
```

### 调试模式

```bash
# 启用详细日志
export LOG_LEVEL=DEBUG

# 启用性能分析
export ENABLE_PROFILING=true

# 启用追踪
export ENABLE_TRACING=true

# 重新启动服务
docker-compose restart aeternova-backend
```

## 监控与日志

### 日志位置

```
/var/log/aeternova/
├── progenitor.log          # 始祖 Agent 日志
├── startup.log             # 启动过程日志
├── agents.log              # Agent 发现日志
└── errors.log              # 错误日志
```

### 监控仪表板

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **Kibana**: http://localhost:5601
- **Jaeger**: http://localhost:16686

## 性能优化

### 建议配置

| 参数 | 开发环境 | 生产环境 |
|------|--------|--------|
| Python Worker | 1 | 4-8 |
| PostgreSQL 连接池 | 5 | 20-50 |
| Redis 最大连接 | 10 | 100 |
| Milvus 缓存 | 512MB | 4GB+ |
| 日志级别 | DEBUG | INFO |

### 性能调优

```bash
# 1. 增加 Worker 进程
# 在 docker-compose 或 uvicorn 配置中

# 2. 启用 Redis 缓存
# 在 backend/config.json 中配置

# 3. 配置数据库连接池
POSTGRES_POOL_SIZE=20
POSTGRES_MAX_OVERFLOW=40

# 4. 启用数据库查询缓存
QUERY_CACHE_TTL=300
```

## 安全注意事项

- ✅ 所有敏感信息存储在环境变量，不提交到版本控制
- ✅ 启用 HTTPS/TLS 加密传输
- ✅ 实施 API 速率限制和请求验证
- ✅ 定期更新依赖包和安全补丁
- ✅ 遵循最小权限原则分配数据库权限

## 支持与反馈

- 📖 [文档中心](https://docs.aeternova.ai)
- 🐛 [Issue 跟踪](https://github.com/aeternova-ai/aeternova/issues)
- 💬 [社区讨论](https://github.com/aeternova-ai/aeternova/discussions)
- 📧 support@aeternova.ai

## 许可证

Apache License 2.0
