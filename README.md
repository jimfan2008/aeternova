# Aeternova - AI 数字员工智能体系统

基于 Docker 的多智能体协作平台，支持数字员工创建、管理、对话和技能管理。

## 🎯 特性

- ✅ **容器化部署** - 每个数字员工是独立的 Docker 容器
- ✅ **记忆隔离** - 每个数字员工有独立的 SQLite 记忆库
- ✅ **技能隔离** - 每个数字员工有独立的技能库
- ✅ **工作空间隔离** - 每个数字员工有独立的工作目录
- ✅ **AI 技能生成** - 自动生成技能代码
- ✅ **向量检索** - 支持语义记忆检索
- ✅ **实时对话** - 支持 WebSocket 实时对话
- ✅ **容器编排** - Docker 容器自动管理

## 🏗️ 架构

```
┌─────────────────────────────────────────────────────────────┐
│                     Aeternova 主系统                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │  前端界面     │  │  API 网关    │  │  Agent Manager │    │
│  │  (Vue3)      │  │  (FastAPI)   │  │  (编排器)     │    │
│  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    数字员工容器集群                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ Agent-001  │  │ Agent-002  │  │ Agent-N    │        │
│  │ 记忆│技能 │  │ 记忆│技能 │  │ 记忆│技能 │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 1. 启动 Docker 服务

```bash
docker compose up -d
```

### 2. 访问应用

- 前端界面: http://localhost:18080
- 后端 API: http://localhost:39000
- 健康检查: http://localhost:39000/health

### 3. 创建第一个数字员工

```bash
curl -X POST http://localhost:39000/api/v1/agents \
  -H "Content-Type: application/json" \
  -d '{
    "name": "助手小A",
    "description": "代码助手",
    "llm_provider": "openai",
    "llm_model": "gpt-4"
  }'
```

### 4. 与数字员工对话

```bash
curl -X POST http://localhost:39000/api/v1/agents/{id}/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "帮我写一个快速排序算法"
  }'
```

## 📁 项目结构

```
aeternova/
├── backend/                    # 后端代码
│   ├── main.py                # FastAPI 应用
│   ├── agent_manager/         # 数字员工管理
│   ├── dialog/               # 对话系统
│   ├── knowledge/             # 知识库
│   ├── orchestrator/         # 编排器
│   └── progenitor/            # 始祖数字员工
├── frontend/                   # 前端代码 (Vue3)
├── zeroclaw-agent/            # 智能体容器模板
├── tests/                      # 测试代码
├── docker-compose.yml          # Docker Compose 配置
└── .env                       # 环境变量配置
```

## 🛠️ 技术栈

### 后端
- **FastAPI** - Web 框架
- **PostgreSQL** - 关系数据库
- **MongoDB** - 文档数据库
- **Neo4j** - 图数据库
- **Redis** - 缓存和消息队列
- **Milvus** - 向量数据库
- **Kafka** - 消息队列
- **LangGraph** - AI 编排

### 前端
- **Vue 3** - 渐进式框架
- **TypeScript** - 类型安全
- **Vite** - 构建工具
- **Pinia** - 状态管理
- **Element Plus** - UI 组件库

### 容器化
- **Docker** - 容器化
- **Docker Compose** - 容器编排
- **Nginx** - 反向代理

## 📡 API 接口

### 数字员工管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/v1/agents` | 创建数字员工 |
| GET | `/api/v1/agents` | 列出所有数字员工 |
| GET | `/api/v1/agents/{id}` | 获取数字员工详情 |
| PUT | `/api/v1/agents/{id}` | 更新数字员工配置 |
| DELETE | `/api/v1/agents/{id}` | 删除数字员工 |
| POST | `/api/v1/agents/{id}/start` | 启动数字员工 |
| POST | `/api/v1/agents/{id}/stop` | 停止数字员工 |

### 记忆管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/agents/{id}/memory` | 获取记忆列表 |
| POST | `/api/v1/agents/{id}/memory` | 添加记忆 |
| GET | `/api/v1/agents/{id}/memory/search` | 搜索记忆 |
| DELETE | `/api/v1/agents/{id}/memory/{mid}` | 删除记忆 |

### 技能管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/agents/{id}/skills` | 获取技能列表 |
| POST | `/api/v1/agents/{id}/skills` | AI 生成技能 |
| POST | `/api/v1/agents/{id}/skills/install` | 安装技能 |
| DELETE | `/api/v1/agents/{id}/skills/{sid}` | 卸载技能 |

## 🔧 配置

### 环境变量

创建 `.env` 文件：

```env
# LLM 配置
LLM_API_KEY=your_api_key
LLM_PROVIDER=openai
LLM_MODEL=gpt-4

# 数据库
POSTGRES_DB=aeternova
POSTGRES_USER=aeternova
POSTGRES_PASSWORD=your_password

# Redis
REDIS_PASSWORD=your_redis_password

# MongoDB
MONGO_PASSWORD=your_mongo_password
```

## 📊 数据存储

### 记忆存储
```
/data/agents/{agent_id}/memory/
├── conversations.db      # SQLite 数据库
└── cache/               # 缓存
```

### 技能存储
```
/data/agents/{agent_id}/skills/
├── skill_001/
└── skill_registry.json   # 技能注册表
```

## 🧪 测试

### 运行所有测试

```bash
pytest tests/ -v
```

### 运行 E2E 测试

```bash
npx playwright test tests/e2e/
```

## 📝 开发指南

### 后端开发

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### 前端开发

```bash
cd frontend
npm install
npm run dev
```

### Docker 开发

```bash
# 开发模式
docker compose up

# 生产模式
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## 🛡️ 安全策略

- HTTPS 加密传输
- SQL 注入防护
- XSS 攻击防护
- DDoS 攻击防护
- 敏感数据脱敏
- 治理层账户 2FA
- 跨公司数据隔离

## 📚 文档

- [架构设计](docs/AGENT_ARCHITECTURE.md)
- [API 文档](http://localhost:39000/docs)
- [测试指南](TEST_GUIDE.md)

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License
