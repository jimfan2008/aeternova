# Aeternova 数字员工智能体系统

基于 zeroclaw 的智能体容器编排系统，每个数字员工是一个独立的 Docker 容器。

## 🎯 特性

- ✅ **容器化部署**: 每个数字员工是独立的 Docker 容器
- ✅ **记忆隔离**: 每个数字员工有独立的 SQLite 记忆库
- ✅ **技能隔离**: 每个数字员工有独立的技能库
- ✅ **工作空间隔离**: 每个数字员工有独立的工作目录
- ✅ **AI 技能生成**: 自动生成技能代码
- ✅ **向量检索**: 支持语义记忆检索
- ✅ **实时对话**: 支持 WebSocket 实时对话
- ✅ **容器编排**: Docker 容器自动管理

## 🏗️ 架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Aeternova 主系统                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  前端界面     │  │  API 网关    │  │  Agent Manager │      │
│  │  (Vue3)      │  │  (FastAPI)   │  │  (编排器)     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    数字员工容器集群                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │ Agent-001  │  │ Agent-002  │  │ Agent-N    │          │
│  │ ┌─────────┐│  │ ┌─────────┐│  │ ┌─────────┐│          │
│  │ │zeroclaw││  │ │zeroclaw││  │ │zeroclaw││          │
│  │ └─────────┘│  │ └─────────┘│  │ └─────────┘│          │
│  │ 记忆│技能 │  │ 记忆│技能 │  │ 记忆│技能 │          │
│  │ 独立卷   │  │ 独立卷   │  │ 独立卷   │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
└─────────────────────────────────────────────────────────────┘
```

## 📁 项目结构

```
aeternova/
├── zeroclaw-agent/              # ZeroClaw 容器模板
│   ├── Dockerfile               # 容器镜像定义
│   └── config.toml              # 默认配置
├── backend/
│   ├── agent_manager/           # 数字员工管理模块
│   │   ├── __init__.py
│   │   ├── agent_manager.py     # 容器编排管理
│   │   ├── memory_system.py     # 记忆存储系统
│   │   ├── skill_system.py      # 技能管理系统
│   │   └── api.py               # FastAPI 接口
│   └── main.py                  # 主应用入口
└── docs/
    └── AGENT_ARCHITECTURE.md    # 架构设计文档
```

## 🚀 快速开始

### 1. 创建数字员工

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

### 2. 启动数字员工

```bash
curl -X POST http://localhost:39000/api/v1/agents/{agent_id}/start
```

### 3. 与数字员工对话

```bash
curl -X POST http://localhost:39000/api/v1/agents/{agent_id}/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "帮我写一个快速排序算法"
  }'
```

### 4. WebSocket 对话

```javascript
const ws = new WebSocket('ws://localhost:39000/ws/agents/{agent_id}/chat');

ws.onopen = () => {
  ws.send(JSON.stringify({ message: '你好' }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('收到回复:', data.message);
};
```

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
| POST | `/api/v1/agents/{id}/restart` | 重启数字员工 |

### 记忆管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/agents/{id}/memory` | 获取记忆列表 |
| POST | `/api/v1/agents/{id}/memory` | 添加记忆 |
| GET | `/api/v1/agents/{id}/memory/search` | 搜索记忆 |
| DELETE | `/api/v1/agents/{id}/memory/{mid}` | 删除记忆 |
| GET | `/api/v1/agents/{id}/memory/stats` | 获取记忆统计 |

### 技能管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/agents/{id}/skills` | 获取技能列表 |
| POST | `/api/v1/agents/{id}/skills` | AI 生成技能 |
| POST | `/api/v1/agents/{id}/skills/install` | 安装技能 |
| DELETE | `/api/v1/agents/{id}/skills/{sid}` | 卸载技能 |

### 对话

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/v1/agents/{id}/chat` | 发送消息 |
| WS | `/ws/agents/{id}/chat` | WebSocket 对话 |

## 🔧 配置

### 环境变量

```env
# LLM 配置
LLM_API_KEY=your_api_key
ANTHROPIC_API_KEY=your_anthropic_key

# Docker 配置
DOCKER_HOST=unix:///var/run/docker.sock

# 数据目录
AGENT_DATA_DIR=/data/agents
```

### 数字员工配置

```toml
# /data/agents/{agent_id}/config.toml

[agent]
name = "助手小A"
description = "代码助手"
autonomy = "supervised"

[providers.models.openai]
provider = "openai"
model = "gpt-4"

default_provider = "openai"
default_model = "gpt-4"

[tools]
enabled = ["shell", "http", "filesystem"]

[memory]
type = "sqlite"
path = "/data/memory/conversations.db"

[skills]
directory = "/data/skills"
```

## 📊 数据存储

### 记忆存储

```
/data/agents/{agent_id}/memory/
├── conversations.db      # SQLite 数据库
│   ├── memories          # 记忆表
│   ├── embeddings        # 向量索引
│   └── metadata          # 元数据
└── cache/               # 缓存
```

### 技能存储

```
/data/agents/{agent_id}/skills/
├── skill_001/
│   ├── manifest.toml    # 技能元数据
│   ├── main.py          # 技能主逻辑
│   └── config.json      # 技能配置
└── skill_registry.json  # 技能注册表
```

### 工作空间

```
/data/agents/{agent_id}/workspace/
├── projects/            # 项目目录
├── temp/               # 临时文件
└── logs/               # 日志
```

## 🛡️ 安全策略

### 权限级别

- `supervised`: 中高风险操作需要审批
- `yolo`: 所有操作直接执行（开发环境）
- `locked`: 禁止所有风险操作

### 沙箱配置

- 限制文件系统访问
- 限制网络请求
- 命令白名单/黑名单
- 资源限制（CPU、内存、磁盘）

## 🔄 下一步

1. ✅ 完成 zeroclaw 镜像构建
2. ✅ 实现容器编排
3. ✅ 实现记忆系统
4. ✅ 实现技能系统
5. ⏳ 集成 LLM API
6. ⏳ 前端界面集成
7. ⏳ 端到端测试

## 📝 示例场景

### 场景1: 创建编程助手

```bash
# 1. 创建数字员工
curl -X POST http://localhost:39000/api/v1/agents \
  -d '{"name": "代码助手", "description": "专业的编程助手", "llm_model": "gpt-4"}'

# 2. 安装内置技能
curl -X POST http://localhost:39000/api/v1/agents/{id}/skills/install \
  -d '{"name": "shell_executor"}'

# 3. 开始对话
curl -X POST http://localhost:39000/api/v1/agents/{id}/chat \
  -d '{"message": "帮我写一个Python的快速排序"}'
```

### 场景2: 创建研究助手

```bash
# 1. 创建数字员工
curl -X POST http://localhost:39000/api/v1/agents \
  -d '{"name": "研究助手", "description": "文献调研和研究助手"}'

# 2. 安装网络搜索技能
curl -X POST http://localhost:39000/api/v1/agents/{id}/skills/install \
  -d '{"name": "web_search"}'

# 3. AI 生成自定义技能
curl -X POST http://localhost:39000/api/v1/agents/{id}/skills \
  -d '{"requirement": "能够搜索arxiv论文并总结摘要"}'
```

## 📚 参考

- [zeroclaw 官方文档](https://github.com/zeroclaw-labs/zeroclaw)
- [zeroclaw 架构设计](https://github.com/zeroclaw-labs/zeroclaw/blob/master/docs/book/src/architecture/overview.md)
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [Docker SDK for Python](https://docker-py.readthedocs.io/)

## 📄 许可证

MIT License
