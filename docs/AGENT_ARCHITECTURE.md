# Aeternova 数字员工智能体系统设计

## 1. 概述

基于 zeroclaw 的数字员工智能体系统，每个数字员工是一个独立的 Docker 容器，拥有：
- 独立的工作空间
- 独立的记忆存储
- 独立的技能库
- 独立的工具集

## 2. zeroclaw 核心特性

### 2.1 架构
```
┌──────────────────────────────────────────────────────────────┐
│ channels (30+ adapters) │ gateway (REST/WS) │ ACP (JSON-RPC) │
│ ↓                                                                      │
│ ZeroClaw runtime                                                      │
│ ┌──────────┬──────────┬──────────┐                             │
│ │ agent    │ security │ SOP      │                             │
│ │ loop     │ policy   │ engine   │                             │
│ └──────────┴──────────┴──────────┘                             │
│ ↓                              ↓                              ↓    │
│ providers                    tools                         memory    │
│ (Anthropic,                (shell,                        (SQLite,   │
│ OpenAI,                    browser,                      embeddings) │
│ Ollama,                    HTTP,                                    │
│ ~20 more)                  hardware)                                │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 关键能力
- **多渠道**: Discord, Telegram, Matrix, Email, Webhook, CLI
- **多LLM**: OpenAI, Anthropic, Ollama, 本地模型
- **记忆系统**: SQLite 本地存储，向量嵌入
- **技能系统**: 可编程SOP，事件触发
- **工具集**: Shell, Browser, HTTP, Hardware, MCP

## 3. 数字员工容器架构

### 3.1 容器模板
```yaml
# zeroclaw-agent/Dockerfile
FROM rust:latest

# 安装依赖
RUN apt-get update && apt-get install -y \
    sqlite3 \
    curl \
    wget \
    git \
    && rm -rf /var/lib/apt/lists/*

# 安装 zeroclaw
RUN curl -fsSL https://raw.githubusercontent.com/zeroclaw-labs/zeroclaw/master/install.sh | bash

# 工作空间
WORKDIR /workspace

# 记忆存储
VOLUME /data/memory

# 技能库
VOLUME /data/skills

# 配置文件
COPY config.toml /root/.zeroclaw/config.toml

CMD ["zeroclaw", "agent"]
```

### 3.2 数字员工工作空间
```
/workspace/
├── memory/              # 记忆存储 (SQLite)
│   ├── conversations.db
│   ├── embeddings.db
│   └── memory.toml
├── skills/              # 技能库
│   ├── skill_001/
│   ├── skill_002/
│   └── skill_registry.json
├── workspace/            # 工作文件
│   ├── projects/
│   └── temp/
└── logs/               # 日志
    └── agent.log
```

### 3.3 隔离策略
1. **进程隔离**: 每个容器独立进程空间
2. **网络隔离**: 独立的网络命名空间
3. **存储隔离**: 独立的卷挂载
4. **资源限制**: CPU、内存、磁盘配额

## 4. 数字员工管理 API

### 4.1 核心接口
```python
# 数字员工管理
POST   /api/v1/agents                    # 创建数字员工
GET    /api/v1/agents                    # 列出所有数字员工
GET    /api/v1/agents/{id}               # 获取数字员工详情
PUT    /api/v1/agents/{id}               # 更新数字员工配置
DELETE /api/v1/agents/{id}               # 删除数字员工
POST   /api/v1/agents/{id}/start        # 启动数字员工
POST   /api/v1/agents/{id}/stop         # 停止数字员工
POST   /api/v1/agents/{id}/restart      # 重启数字员工

# 记忆管理
GET    /api/v1/agents/{id}/memory       # 获取记忆
POST   /api/v1/agents/{id}/memory        # 添加记忆
DELETE /api/v1/agents/{id}/memory/{mid} # 删除记忆

# 技能管理
GET    /api/v1/agents/{id}/skills        # 获取技能列表
POST   /api/v1/agents/{id}/skills        # 安装技能
DELETE /api/v1/agents/{id}/skills/{sid}  # 卸载技能

# 对话接口
POST   /api/v1/agents/{id}/chat         # 发送消息
WS     /ws/agents/{id}/chat             # WebSocket 对话
```

### 4.2 数据模型
```python
class DigitalAgent:
    id: str                              # 唯一标识
    name: str                            # 名称
    description: str                      # 描述
    llm_provider: str                    # LLM提供商
    llm_model: str                       # 模型
    container_id: str                    # Docker容器ID
    workspace_path: str                  # 工作空间路径
    memory_volume: str                   # 记忆卷
    skills_volume: str                   # 技能卷
    status: str                          # 运行状态
    created_at: datetime                 # 创建时间
    updated_at: datetime                 # 更新时间

class AgentMemory:
    id: str
    agent_id: str
    content: str                         # 记忆内容
    embedding: List[float]               # 向量嵌入
    category: str                        # 类别
    importance: float                    # 重要性
    created_at: datetime

class AgentSkill:
    id: str
    agent_id: str
    name: str                            # 技能名称
    description: str                     # 技能描述
    version: str                          # 版本
    code_path: str                       # 代码路径
    enabled: bool                         # 是否启用
    created_at: datetime
```

## 5. 容器编排

### 5.1 Docker Compose 配置
```yaml
version: '3.8'

services:
  # 数字员工管理器
  agent-manager:
    build: ./agent-manager
    ports:
      - "39000:8000"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - agent_data:/data
    environment:
      - DOCKER_HOST=unix:///var/run/docker.sock

  # 数字员工模板（按需创建）
  # zeroclaw-agent-{uuid}:
  #   image: zeroclaw/agent:latest
  #   volumes:
  #     - agent_{id}_memory:/data/memory
  #     - agent_{id}_skills:/data/skills
  #     - agent_{id}_workspace:/workspace
  #   environment:
  #     - AGENT_ID={uuid}
  #     - LLM_API_KEY=${LLM_API_KEY}

volumes:
  agent_data:
```

### 5.2 容器生命周期
```
创建数字员工
    ↓
复制zeroclaw镜像
    ↓
创建独立卷（记忆、技能、工作空间）
    ↓
启动容器
    ↓
初始化（导入技能、同步记忆）
    ↓
运行中 ←→ 停止 ←→ 重启
    ↓
删除（清理卷、容器）
```

## 6. 记忆系统

### 6.1 记忆类型
1. **短期记忆**: 当前对话上下文
2. **长期记忆**: 重要事件、偏好设置
3. **技能记忆**: 学会的技能、经验

### 6.2 记忆存储
```sql
CREATE TABLE memories (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding BLOB,
    category TEXT,
    importance REAL DEFAULT 0.5,
    access_count INTEGER DEFAULT 0,
    last_accessed DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (agent_id) REFERENCES agents(id)
);

CREATE INDEX idx_memories_agent ON memories(agent_id);
CREATE INDEX idx_memories_category ON memories(category);
CREATE INDEX idx_memories_importance ON memories(importance DESC);
```

### 6.3 记忆检索
```python
async def retrieve_memories(agent_id: str, query: str, limit: int = 10):
    # 1. 将查询向量化
    query_embedding = await embed(query)
    
    # 2. 向量相似度搜索
    memories = await db.execute("""
        SELECT * FROM memories 
        WHERE agent_id = ?
        ORDER BY importance DESC, last_accessed DESC
        LIMIT ?
    """, (agent_id, limit))
    
    # 3. 返回相关记忆
    return memories
```

## 7. 技能系统

### 7.1 技能结构
```
skill/
├── manifest.toml          # 技能元数据
├── main.py               # 技能主逻辑
├── tools/               # 工具函数
├── prompts/             # 提示词模板
└── assets/              # 静态资源
```

### 7.2 技能清单
1. **文件操作**: 读取、写入、搜索文件
2. **Shell命令**: 执行系统命令
3. **Web搜索**: 搜索互联网
4. **代码执行**: 运行Python/JS代码
5. **API调用**: 发送HTTP请求
6. **数据库**: 执行SQL查询
7. **Git操作**: 版本控制

### 7.3 技能生成
```python
async def generate_skill(agent_id: str, requirement: str):
    # 1. 分析需求
    analysis = await analyze_requirement(requirement)
    
    # 2. 生成技能代码
    code = await generate_skill_code(analysis)
    
    # 3. 保存技能
    skill_path = save_skill(agent_id, code)
    
    # 4. 安装技能
    await install_skill(agent_id, skill_path)
    
    # 5. 测试技能
    await test_skill(agent_id, skill_path)
    
    return skill_id
```

## 8. 安全策略

### 8.1 权限级别
```toml
[security]
# 自主级别
autonomy = "supervised"  # supervised | yolo | locked

# 高风险操作需要审批
approval_required_for = [
    "shell::sudo",
    "shell::rm -rf",
    "network::curl -X POST",
]

# 禁止的操作
blocked_commands = [
    "rm -rf /",
    "dd if=",
    ":(){ :|:& };:",
]
```

### 8.2 沙箱配置
```toml
[sandbox]
type = "bubblewrap"  # bubblewrap | landlock | docker

[workspace]
root = "/workspace"
allowed_paths = [
    "/workspace",
    "/tmp",
]
denied_paths = [
    "/etc",
    "/root/.ssh",
    "/var/secrets",
]
```

## 9. 实施计划

### Phase 1: 基础架构 (1-2天)
- [ ] zeroclaw 容器模板
- [ ] 容器管理服务
- [ ] 基础 API

### Phase 2: 记忆系统 (2-3天)
- [ ] 记忆存储
- [ ] 向量检索
- [ ] 记忆管理 API

### Phase 3: 技能系统 (3-5天)
- [ ] 技能框架
- [ ] 核心技能
- [ ] 技能市场

### Phase 4: 集成测试 (2-3天)
- [ ] 端到端测试
- [ ] 性能测试
- [ ] 安全测试

## 10. API 示例

### 创建数字员工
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

### 与数字员工对话
```bash
curl -X POST http://localhost:39000/api/v1/agents/{id}/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "帮我写一个快速排序算法"
  }'
```

### 查看记忆
```bash
curl http://localhost:39000/api/v1/agents/{id}/memory
```

### 安装技能
```bash
curl -X POST http://localhost:39000/api/v1/agents/{id}/skills \
  -H "Content-Type: application/json" \
  -d '{
    "name": "代码审查",
    "source": "marketplace",
    "version": "1.0.0"
  }'
```
