# Aeternova｜恒衍——AI原生集团公司管理系统 技术设计文档

---

# **1. 实现模型**

## **1.1 上下文视图**

### 系统边界与AI原生交互范式

Aeternova系统以**AI Agent为一等公民**，一切设计服务于AI的感知-推理-行动循环。人类唯一的入口是自然语言对话，指令解析本身就是LLM任务，不是规则匹配。系统上下文视图如下：

```
┌─────────────────────────────────────────────────────────────────────────┐
│                  Aeternova AI原生核心系统                                │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │              LangGraph 编排层 (系统核心驱动引擎)                   │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │    │
│  │  │指令理解   │ │目标对齐   │ │流程推理   │ │协作调度   │          │    │
│  │  │Node      │ │Node      │ │Node      │ │Node      │          │    │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │    │
│  │  │知识检索   │ │成本决策   │ │治理监督   │ │蒸馏学习   │          │    │
│  │  │Node      │ │Node      │ │Node      │ │Node      │          │    │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │    │
│  │  所有Node = AI Agent能力单元，边 = LLM条件路由                      │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │              RAG + 知识图谱 双路知识引擎                           │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │    │
│  │  │向量数据库 │ │Embedding │ │知识图谱   │ │重排序     │          │    │
│  │  │(Milvus)  │ │Model     │ │(Neo4j)   │ │(Reranker)│          │    │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │              AI Agent 集群运行时                                    │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │    │
│  │  │Agent-A   │ │Agent-B   │ │Progenitor│ │AdapterPod│          │    │
│  │  │(执行员)  │ │(协调员)  │ │(始祖)    │ │(第三方)  │          │    │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │    │
│  │  每个Agent = 独立LangGraph子图 + 自己的State + 工具集              │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
         ▲              ▲              ▲              ▲
         │              │              │              │
    ┌────┴────┐   ┌────┴────┐   ┌────┴────┐   ┌────┴────┐
    │WEB对话  │   │微信对话 │   │LLM推理  │   │事件感知 │
    │(人类)   │   │框(人类) │   │API集群  │   │总线     │
    └─────────┘   └─────────┘   └─────────┘   └─────────┘
```

**AI原生外部连接关系：**

| 外部实体 | 交互方向 | 交互内容 | AI原生意义 |
|---------|---------|---------|-----------|
| 人类用户（WEB对话框） | 人类→AI | 自然语言指令（唯一入口） | LLM直接解析，不经过规则路由 |
| 人类用户（微信对话框） | 人类→AI | 自然语言指令（移动端入口） | LLM直接解析，对话驱动一切 |
| LLM推理API集群 | AI→外部 | 模型推理请求/流式响应 | AI Agent的核心智能来源 |
| 事件感知总线 | 系统→AI | 系统事件/心跳/异常 | 进入AI的感知-推理-行动循环 |
| 始祖数字员工 (Progenitor) | 系统→AI | 冷启动/安装/初始化/引导 | 系统冷启动核心，无它系统无法运行 |
| 第三方Agent框架 | 外部→AI | MCP/ACP/HTTP协议接入 | AgentAdapter统一适配，扩展AI能力边界 |

## **1.2 服务/组件总体架构**

### 架构风格：AI原生架构（拒绝传统微服务）

采用**LangGraph编排 + RAG/知识图谱双路召回 + 事件驱动AI感知**的AI原生架构，彻底抛弃传统微服务编排模式：

- **LangGraph编排层（核心）**：所有业务流程由LangGraph StateGraph驱动，节点=AI Agent能力，边=LLM条件路由，State=业务上下文
- **RAG+知识图谱双路知识引擎**：知识检索用向量语义检索+知识图谱结构化推理的双路召回，不是数据库查询
- **AI Agent集群运行时**：每个AI Agent是独立的LangGraph子图，拥有自己的State、工具集、记忆、推理循环
- **对话驱动一切**：人类唯一入口=自然语言对话，指令解析=LLM任务，不是规则匹配
- **事件驱动+AI感知**：系统事件不是触发传统handler，而是进入AI的感知-推理-行动循环
- **始祖数字员工(Progenitor Agent)**：系统的第一个AI数字员工，负责冷启动、安装、初始化配置、引导创建其他AI数字员工，本身也是LangGraph子图
- **AI可懂知识体系**：系统自身的配置、元数据、业务规则、流程定义等，全部以AI可理解的知识形式存入知识库
- **系统管理即AI流程**：配置变更/运维/扩容/备份等由AI数字员工调用skill和tool执行，管理流程本身是LangGraph编排的AI流程，有工单、有追溯、有反思
- **Skill/Tool原生，不暴露传统API**：所有能力以LangGraph @tool装饰器形式暴露，AI Agent不通过REST API调用执行业务

### 总体架构图

```
┌───────────────────────────────────────────────────────────────────────────┐
│                   对话接入层 (Dialog Access Layer)                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                   │
│  │ WEB对话框     │  │ 微信对话框    │  │ 对话状态管理  │                   │
│  │ (WebSocket)  │  │ (WeChat API) │  │ (Redis State)│                   │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                   │
└─────────┼──────────────────┼──────────────────┼──────────────────────────┘
          │                  │                  │
          ▼                  ▼                  ▼
┌───────────────────────────────────────────────────────────────────────────┐
│              LangGraph 编排层 (核心驱动引擎)                                │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────┐    │
│  │               主编排图 (Master Orchestrator Graph)                  │    │
│  │                                                                     │    │
│  │  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐        │    │
│  │  │指令理解  │───▶│意图推理  │───▶│上下文   │───▶│执行规划  │        │    │
│  │  │Node     │    │Node     │    │增强Node │    │Node     │        │    │
│  │  └─────────┘    └─────────┘    └─────────┘    └─────────┘        │    │
│  │       │                                              │            │    │
│  │       │          LLM条件路由                          │            │    │
│  │       ▼                                              ▼            │    │
│  │  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐        │    │
│  │  │知识检索  │◀──│结果融合  │◀──│行动执行  │◀──│Agent派发 │        │    │
│  │  │Node     │    │Node     │    │Node     │    │Node     │        │    │
│  │  └─────────┘    └─────────┘    └─────────┘    └─────────┘        │    │
│  │       │                                              │            │    │
│  │       ▼                                              ▼            │    │
│  │  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐        │    │
│  │  │反思学习  │───▶│蒸馏提炼  │───▶│状态更新  │───▶│结果反馈  │        │    │
│  │  │Node     │    │Node     │    │Node     │    │Node     │        │    │
│  │  └─────────┘    └─────────┘    └─────────┘    └─────────┘        │    │
│  └───────────────────────────────────────────────────────────────────┘    │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────┐    │
│  │              子编排图 (Agent Sub-Graphs)                            │    │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐ │    │
│  │  │目标管理    │  │流程推理     │  │协作调度     │  │治理监督     │ │    │
│  │  │SubGraph   │  │SubGraph    │  │SubGraph    │  │SubGraph    │ │    │
│  │  └────────────┘  └────────────┘  └────────────┘  └────────────┘ │    │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐ │    │
│  │  │工单管理    │  │成本决策     │  │多公司管理   │  │组织架构     │ │    │
│  │  │SubGraph   │  │SubGraph    │  │SubGraph    │  │SubGraph    │ │    │
│  │  └────────────┘  └────────────┘  └────────────┘  └────────────┘ │    │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐ │    │
│  │  │始祖数字员工│  │系统管理AI   │  │蒸馏学习     │  │知识引擎     │ │    │
│  │  │SubGraph   │  │流程SubGraph │  │SubGraph    │  │SubGraph    │ │    │
│  │  │(Progenitor)│  │(管理=AI流程)│  │            │  │            │ │    │
│  │  └────────────┘  └────────────┘  └────────────┘  └────────────┘ │    │
│  └───────────────────────────────────────────────────────────────────┘    │
└───────────────────────────────────────────────────────────────────────────┘
          │                              │                              │
          ▼                              ▼                              ▼
┌───────────────────────────────────────────────────────────────────────────┐
│           RAG + 知识图谱 双路知识引擎 (Dual-Path Knowledge Engine)         │
│                                                                             │
│  ┌─────────────── 语义检索路径 (Path-A: RAG) ──────────────────────┐      │
│  │  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   │      │
│  │  │Query     │──▶│Embedding │──▶│向量数据库│──▶│语义相似  │   │      │
│  │  │Transform │   │Model     │   │(Milvus)  │   │度检索    │   │      │
│  │  └──────────┘   └──────────┘   └──────────┘   └──────────┘   │      │
│  └─────────────────────────────────────────────────────────────────┘      │
│                                                                             │
│  ┌─────────────── 结构化推理路径 (Path-B: KG) ─────────────────────┐      │
│  │  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   │      │
│  │  │实体识别  │──▶│关系抽取  │──▶│知识图谱  │──▶│图推理    │   │      │
│  │  │(NER)     │   │(RE)      │   │(Neo4j)   │   │(Cypher)  │   │      │
│  │  └──────────┘   └──────────┘   └──────────┘   └──────────┘   │      │
│  └─────────────────────────────────────────────────────────────────┘      │
│                                                                             │
│  ┌─────────────── 融合与重排序 ──────────────────────────────────────┐    │
│  │  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐     │    │
│  │  │双路结果  │──▶│Reranker  │──▶│上下文    │──▶│LLM增强   │     │    │
│  │  │融合      │   │重排序    │   │窗口构建  │   │生成      │     │    │
│  │  └──────────┘   └──────────┘   └──────────┘   └──────────┘     │    │
│  └────────────────────────────────────────────────────────────────────┘    │
└───────────────────────────────────────────────────────────────────────────┘
          │                              │                              │
          ▼                              ▼                              ▼
┌───────────────────────────────────────────────────────────────────────────┐
│              AI Agent 集群运行时 (Agent Cluster Runtime)                   │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐         │
│  │ Agent Pod  │  │ Agent Pod  │  │ Agent Pod  │  │AdapterPod  │         │
│  │ ┌────────┐ │  │ ┌────────┐ │  │ ┌────────┐ │  │ ┌────────┐ │         │
│  │ │LangGraph│ │  │ │LangGraph│ │  │ │LangGraph│ │  │ │Agent   │ │         │
│  │ │SubGraph │ │  │ │SubGraph │ │  │ │SubGraph │ │  │ │Adapter │ │         │
│  │ ├────────┤ │  │ ├────────┤ │  │ ├────────┤ │  │ ├────────┤ │         │
│  │ │Tool Set │ │  │ │Tool Set │ │  │ │Tool Set │ │  │ │MCP/ACP │ │         │
│  │ ├────────┤ │  │ ├────────┤ │  │ ├────────┤ │  │ │/HTTP    │ │         │
│  │ │Memory   │ │  │ │Memory   │ │  │ │Memory   │ │  │ ├────────┤ │         │
│  │ ├────────┤ │  │ ├────────┤ │  │ ├────────┤ │  │ │Memory   │ │         │
│  │ │State    │ │  │ │State    │ │  │ │State    │ │  │ └────────┘ │         │
│  │ └────────┘ │  │ └────────┘ │  │ └────────┘ │  │            │         │
│  └────────────┘  └────────────┘  └────────────┘  └────────────┘         │
│  每个Agent Pod = LangGraph子图 + 工具集 + 记忆 + 状态                     │
│  AdapterPod = AgentAdapter包装器，统一调度第三方Agent                      │
└───────────────────────────────────────────────────────────────────────────┘
          │                              │                              │
          ▼                              ▼                              ▼
┌───────────────────────────────────────────────────────────────────────────┐
│              事件感知层 (Event Perception Layer)                           │
│  ┌────────────────────┐  ┌────────────────────┐  ┌──────────────────┐   │
│  │ 事件总线 (Kafka)    │  │ AI感知-推理-行动   │  │ 心跳事件流       │   │
│  │ - 系统事件          │  │ 循环触发器         │  │ - Agent心跳      │   │
│  │ - 业务事件          │  │ (非传统handler)    │  │ - 异常检测       │   │
│  │ - 知识变更事件      │  │                    │  │ - 自动委派       │   │
│  └────────────────────┘  └────────────────────┘  └──────────────────┘   │
└───────────────────────────────────────────────────────────────────────────┘
          │                              │                              │
          ▼                              ▼                              ▼
┌───────────────────────────────────────────────────────────────────────────┐
│              AI原生数据层 (AI-Native Data Layer)                          │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐         │
│  │ Milvus     │  │ Neo4j      │  │ PostgreSQL │  │ Redis      │         │
│  │ (向量存储) │  │ (知识图谱) │  │ (业务数据) │  │ (Agent状态)│         │
│  └────────────┘  └────────────┘  └────────────┘  └────────────┘         │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐         │
│  │ MongoDB    │  │ MinIO/S3   │  │ ClickHouse │  │ Elasticsearch│       │
│  │ (文档/工单)│  │ (文件存储) │  │ (分析报表) │  │ (日志检索)  │       │
│  └────────────┘  └────────────┘  └────────────┘  └────────────┘         │
└───────────────────────────────────────────────────────────────────────────┘
```

### LangGraph编排核心设计

#### 主编排图 (Master Orchestrator Graph)

主编排图是系统的核心驱动引擎，所有人类指令和系统事件都通过它进入AI的推理-行动循环。

```python
# 主编排图State定义（概念模型）
class MasterState(TypedDict):
    # 对话上下文
    dialog_id: str                    # 对话ID
    user_input: str                   # 人类自然语言输入
    dialog_history: list[Message]     # 对话历史
    
    # LLM推理结果
    intent: Intent                    # LLM推理的意图
    entities: list[Entity]            # LLM抽取的实体
    confidence: float                 # 意图置信度
    
    # 知识检索结果
    rag_results: list[Document]       # RAG语义检索结果
    kg_results: list[Triple]          # 知识图谱推理结果
    fused_context: str                # 融合后的上下文
    
    # 执行规划
    execution_plan: list[Action]      # AI生成的执行计划
    current_action: Action            # 当前执行的动作
    
    # 执行结果
    action_results: list[Result]      # 各动作执行结果
    final_response: str               # 最终返回给人类的结果
    
    # 反思学习
    reflection: Reflection            # 反思报告
    distilled_knowledge: list[Knowledge]  # 蒸馏出的新知识
    
    # 系统上下文
    agent_id: str                     # 执行AI Agent ID
    tenant_id: str                    # 租户（公司）ID
    org_context: OrgContext           # 组织架构上下文
    budget_context: BudgetContext     # 预算上下文
    
    # 审计与版本
    ticket_id: str                    # 关联工单ID
    audit_trace: list[AuditStep]     # 审计轨迹
```

#### LangGraph节点定义

| 节点名称 | AI能力 | 核心逻辑 | 使用的LLM/工具 |
|---------|--------|---------|---------------|
| 指令理解Node | 自然语言理解 | LLM解析人类指令，提取意图、实体、约束条件 | GPT-4o/Claude + 意图分类Prompt |
| 意图推理Node | 深度推理 | LLM推理指令的深层意图，处理模糊/多义指令 | GPT-4o + 思维链Prompt |
| 上下文增强Node | RAG检索 | 双路知识检索增强上下文，填充业务背景 | RAG+KG双路召回 |
| 执行规划Node | 规划推理 | LLM生成多步执行计划，确定调用哪些SubGraph | GPT-4o + 规划Prompt |
| Agent派发Node | 智能调度 | AI自主选择最合适的Agent执行，不是规则路由 | 负载评估+能力匹配推理 |
| 行动执行Node | 任务执行 | 调用SubGraph或Tool执行具体动作 | SubGraph/Tool调用 |
| 知识检索Node | RAG+KG | 实时检索知识支撑执行 | Milvus+Neo4j双路检索 |
| 结果融合Node | 推理融合 | LLM融合多源结果，生成连贯响应 | GPT-4o + 融合Prompt |
| 反思学习Node | 自我反思 | 执行后自动反思，提取经验教训 | GPT-4o + 反思Prompt |
| 蒸馏提炼Node | 知识蒸馏 | 从执行过程中提炼可复用知识 | LLM + 结构化抽取 |
| 状态更新Node | 状态管理 | 更新Agent State、工单、目标进度等 | State管理Tool |
| 结果反馈Node | 响应生成 | 生成自然语言/图表/文件形式的结果 | LLM + 渲染Tool |

#### LangGraph条件边定义（LLM路由，非规则路由）

```python
# 条件边 = LLM推理决策，不是if-else规则
def route_after_intent(state: MasterState) -> str:
    """LLM推理决定路由，不是规则匹配"""
    # LLM根据意图置信度、上下文复杂度、是否需要知识增强
    # 自主决定下一步走哪个节点
    ...

def route_after_planning(state: MasterState) -> str:
    """LLM推理决定执行路径"""
    # LLM根据执行计划的复杂度、涉及SubGraph数量
    # 自主决定单Agent执行 or 多Agent协作 or 人类审批
    ...

def route_after_execution(state: MasterState) -> str:
    """LLM推理决定后续动作"""
    # LLM根据执行结果判断：成功→结果融合；失败→重试/降级；需人类→审批等待
    ...
```

**核心原则：所有路由决策由LLM推理完成，不是硬编码规则。**

#### 各SubGraph设计（覆盖14个功能模块）

##### M-01 目标管理SubGraph

```python
class GoalState(TypedDict):
    goal_id: str
    goal_hierarchy: str          # 集团/公司/部门/AI
    parent_goal: str
    child_goals: list[str]
    target_value: float
    current_value: float
    alignment_status: AlignmentStatus
    decomposition_plan: list[Goal]    # AI生成的拆解计划
    audit_trail: list[AuditStep]

# 节点：目标创建→AI拆解推理→对齐校验→进度跟踪→偏差预警→版本记录
# 条件边：拆解是否对齐？→ 是→确认 / 否→AI生成调整建议
# Tool：goal_create, goal_decompose, goal_align_check, goal_track, goal_adjust
```

##### M-02 流程推理SubGraph

```python
class ProcessState(TypedDict):
    process_id: str
    process_graph: dict           # 流程本身就是一个LangGraph
    current_node: str
    execution_context: dict
    goal_alignment: str           # 关联目标
    audit_trail: list[AuditStep]

# 节点：流程设计推理→节点配置推理→触发条件推理→执行→流转条件推理→异常处理推理→追溯记录
# 关键：流程本身也是LangGraph图，AI推理决定流转方向，不是规则引擎
# Tool：process_design, process_execute, process_monitor, process_trace
```

##### M-03 协作调度SubGraph

```python
class CollaborationState(TypedDict):
    task_id: str
    sub_tasks: list[Task]
    agent_assignments: dict       # AI推理的分配方案
    collaboration_graph: dict     # 协作关系DAG
    audit_trail: list[AuditStep]

# 节点：任务拆分推理→能力匹配推理→负载评估→分配决策→协作沟通→结果汇聚
# 条件边：是否需要跨Agent协作？→ 是→多Agent会话 / 否→单Agent执行
# Tool：task_decompose, agent_assign, collaboration_chat, load_balance
```

##### M-04 工单管理SubGraph

```python
class TicketState(TypedDict):
    ticket_id: str
    source: str                   # 人类指令/AI决策/系统操作
    content: str
    executor_agent_id: str
    execution_trace: list[ExecutionStep]
    status: str
    audit_trail: list[AuditStep]

# 节点：工单自动创建→状态流转推理→成果验证推理→归档管理→多维查询
# 条件边：验证是否通过？→ 是→归档 / 否→退回重执行
# Tool：ticket_create, ticket_update, ticket_query, ticket_verify, ticket_archive
```

##### M-05 成本决策SubGraph

```python
class BudgetState(TypedDict):
    budget_id: str
    level: str                    # 集团/公司/部门/AI
    total_amount: float
    used_amount: float
    alert_threshold: float
    cost_records: list[CostRecord]
    audit_trail: list[AuditStep]

# 节点：预算配置推理→预算分配推理→成本实时记录→预警检测推理→报表生成→优化建议推理
# 条件边：预算是否超限？→ 是→阻断+通知 / 否→继续
# Tool：budget_config, budget_check, cost_record, cost_report, cost_optimize
```

##### M-06 多公司管理SubGraph

```python
class CompanyState(TypedDict):
    company_id: str
    company_info: CompanyInfo
    data_isolation: DataIsolationConfig
    cross_company_tasks: list[Task]
    audit_trail: list[AuditStep]

# 节点：公司创建推理→数据隔离配置→状态管理→跨公司协作推理→统一管控
# 条件边：是否跨公司操作？→ 是→授权校验推理 / 否→本域执行
# Tool：company_create, company_manage, data_isolation, cross_company_task, unified_control
```

##### M-07 组织架构SubGraph

```python
class OrgState(TypedDict):
    org_node_id: str
    org_structure: dict           # 组织架构树
    positions: list[Position]
    members: list[Member]
    audit_trail: list[AuditStep]

# 节点：架构编辑推理→层级关系维护→岗位配置推理→隶属分配→架构级联同步→版本记录
# 条件边：变更是否影响关联？→ 是→级联更新推理 / 否→直接变更
# Tool：org_update, position_config, member_assign, org_sync, org_template
```

##### M-08 治理监督SubGraph

```python
class GovernanceState(TypedDict):
    monitoring_scope: str
    dashboard_data: dict
    anomalies: list[Anomaly]
    pending_approvals: list[Approval]
    audit_trail: list[AuditStep]

# 节点：全局指标聚合推理→异常检测推理→审批流程推理→决策记录→预警推送
# 条件边：异常严重度？→ 低→AI自主处理 / 高→通知治理层
# Tool：dashboard_aggregate, approval_submit, decision_record, anomaly_detect
```

##### M-09 知识引擎SubGraph

```python
class KnowledgeState(TypedDict):
    knowledge_id: str
    level: str                    # 集团/公司/部门/个人
    rag_results: list[Document]
    kg_results: list[Triple]
    fused_result: list[Document]
    audit_trail: list[AuditStep]

# 节点：Query理解→双路并行检索→结果融合→重排序→版本管理→变更事件发布
# Tool：knowledge_search, knowledge_upsert, knowledge_delete, external_collect
```

##### M-10 蒸馏学习SubGraph

```python
class DistillationState(TypedDict):
    distill_id: str
    source_data: list[DataSource]
    distilled_knowledge: list[Knowledge]
    distilled_skills: list[Skill]
    audit_trail: list[AuditStep]

# 节点：数据采集→隐性知识挖掘推理→结构化推理→入库→Skill转化推理→流程落地→效果评估
# Tool：distill_collect, distill_extract, distill_structurize, distill_to_skill
```

##### M-11 始祖数字员工SubGraph (Progenitor Agent)

```python
class ProgenitorState(TypedDict):
    phase: '安装' | '初始化' | '引导' | '创建Agent' | '配置知识' | '就绪'
    install_progress: InstallProgress
    init_config: SystemInitConfig
    created_agents: list[str]
    system_knowledge_status: dict
    bootstrap_errors: list[Error]
    audit_trail: list[AuditStep]

# 节点：环境检测→依赖安装→系统初始化→知识库初始化→创建首个管理Agent→引导配置→就绪通知
# 条件边：安装成功？→ 初始化 / 失败→重试/报错；初始化完成？→ 创建Agent / 继续
# Tool：sys_install, sys_init_config, sys_bootstrap_agent, sys_knowledge_seed, sys_health_check
```

##### M-12 系统管理AI流程SubGraph

```python
class SysMgmtState(TypedDict):
    operation: '配置变更' | '运维' | '扩容' | '备份' | '恢复' | '升级' | '巡检'
    target_component: str
    operation_plan: list[Action]
    execution_result: list[Result]
    ticket_id: str
    reflection: Reflection
    risk_level: str
    audit_trail: list[AuditStep]

# 节点：管理需求理解→风险等级评估推理→操作规划推理→审批推理→执行→验证→反思→版本记录
# 条件边：操作风险等级？→ 低→AI自主执行 / 中→通知管理层 / 高→需治理层审批
# Tool：sys_config_change, sys_backup, sys_restore, sys_scale, sys_upgrade, sys_inspect
```

##### M-13 AI可懂知识体系SubGraph

```python
class SystemKnowledgeState(TypedDict):
    knowledge_type: str           # SystemConfig/BusinessRule/FlowDefinition/MetaSchema/ProgenitorState/SysMgmtRecord
    semantic_repr: str            # 语义表示
    structured_repr: str          # 结构化表示
    graph_repr: str               # 图谱表示
    version: int
    depends_on: list[str]
    depended_by: list[str]
    audit_trail: list[AuditStep]

# 节点：知识语义化推理→三态表示生成→依赖关系建模→入库（向量+图谱+元数据）→版本管理→变更事件
# Tool：system_knowledge_read, system_knowledge_write, system_knowledge_query
```

##### M-14 第三方Agent适配SubGraph

```python
class AgentAdapterState(TypedDict):
    adapter_id: str
    protocol: str                 # MCP/ACP/HTTP
    agent_type: str               # OpenClaw/Hermes/Custom
    capabilities: list[Capability]
    status: str
    audit_trail: list[AuditStep]

# 节点：适配器注册→协议连接→能力发现→统一调度→状态管理→心跳监测
# Tool：adapter_register, adapter_execute, adapter_health_check, adapter_manage
```

### AI Agent运行时设计

每个AI数字员工是一个独立的Agent Pod，运行自己的LangGraph子图：

```
┌─────────────────────────────────────────────────────────┐
│                    AI Agent Pod                          │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │  LangGraph SubGraph (Agent的"大脑")               │   │
│  │                                                    │   │
│  │  感知 ──▶ 推理 ──▶ 规划 ──▶ 行动 ──▶ 反思        │   │
│  │   │                                │       │      │   │
│  │   │     LLM驱动的推理循环           │       │      │   │
│  │   ▼                                ▼       ▼      │   │
│  │  事件感知                        执行    学习     │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ Tool Set │  │ Memory   │  │ State    │              │
│  │ ┌──────┐ │  │ ┌──────┐ │  │ ┌──────┐ │              │
│  │ │知识检索│ │  │ │短期   │ │  │ │当前  │ │              │
│  │ │工具   │ │  │ │记忆   │ │  │ │任务  │ │              │
│  │ ├──────┤ │  │ ├──────┤ │  │ ├──────┤ │              │
│  │ │数据操作│ │  │ │长期   │ │  │ │上下文│ │              │
│  │ │工具   │ │  │ │记忆   │ │  │ │状态  │ │              │
│  │ ├──────┤ │  │ ├──────┤ │  │ ├──────┤ │              │
│  │ │通信   │ │  │ │episodic│ │  │ │历史  │ │              │
│  │ │工具   │ │  │ │记忆   │ │  │ │记录  │ │              │
│  │ └──────┘ │  │ └──────┘ │  │ └──────┘ │              │
│  └──────────┘  └──────────┘  └──────────┘              │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │  心跳上报 → 事件监听 → 状态同步 → 审计记录        │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### Agent Adapter Layer架构设计

第三方Agent适配层允许将OpenClaw、Hermes Agent等外部Agent框架注册为Aeternova数字员工，与原生LangGraph Agent统一调度管理。

```python
class AgentAdapter(ABC):
    agent_id: str           # Aeternova内唯一ID
    agent_type: str          # "mcp" / "acp" / "http" / "openclaw" / "hermes"
    capabilities: list       # 能力标签列表
    status: str              # 启用/停用

    async def execute(prompt, context) -> AgentResult
    async def get_capabilities() -> list[Capability]
    async def health_check() -> HealthStatus
    async def initialize()
    async def shutdown()
```

| 协议 | 适配器 | 对接系统 | 接入方式 |
|------|--------|---------|---------|
| MCP (Model Context Protocol) | MCPAdapter | 任何MCP兼容Agent | TCP/stdio |
| ACP (Agent Client Protocol) | ACPAdapter | OpenClaw Codex, Claude Code, Hermes | stdio JSON-RPC |
| HTTP (OpenAI-compatible) | HTTPAdapter | 任何OpenAI兼容HTTP API | HTTP POST |
| ACP (封装) | OpenClawAdapter | OpenClaw Agent | ACP子进程 |
| ACP / HTTP | HermesAdapter | Hermes Agent | ACP子进程或HTTP |

### 技术选型

| 层次 | 技术组件 | 选型理由 |
|------|---------|---------|
| **LangGraph编排** | LangGraph (Python) + LangChain | AI原生编排框架，StateGraph+节点+条件边，流程即AI可推理的图 |
| **Agent运行时** | LangGraph Agent Executor + 自研Agent Pod | 每个Agent独立子图+工具集+记忆+状态 |
| **前端（WEB对话框）** | Vue 3 + TypeScript + Vite | 响应式、轻量级，对话框交互场景 |
| **前端UI框架** | Element Plus + 自定义对话组件 | 对话框界面，支持富文本/图表/文件渲染 |
| **LLM推理** | GPT-4o / Claude-3.5 / 千问-Max + 本地部署备选 | 指令理解、意图推理、规划推理的核心智能 |
| **Embedding模型** | BGE-M3 / text-embedding-3-large | 多语言、长文本、高维度向量表示 |
| **向量数据库** | Milvus 2.x | 亿级向量检索，支持多租户、标量过滤、混合检索 |
| **知识图谱** | Neo4j 5.x | 图结构存储与Cypher推理，支持实体关系建模与路径查询 |
| **Reranker** | BGE-Reranker-v2-M3 / Cohere Rerank | 双路检索结果重排序，提升检索精度 |
| **关系数据库** | PostgreSQL (Citus分布式) | 业务结构化数据，多租户数据隔离(RLS) |
| **文档数据库** | MongoDB | 工单详情、流程定义、Agent记忆等文档数据 |
| **缓存** | Redis Cluster | Agent状态缓存、对话状态、分布式锁、心跳缓存 |
| **文件存储** | MinIO (兼容S3) | 分布式对象存储，100MB+附件 |
| **分析数据库** | ClickHouse | 成本报表、运营指标实时分析 |
| **日志检索** | Elasticsearch | 日志分析、审计日志查询 |
| **事件总线** | Apache Kafka | 高吞吐事件流，系统事件→AI感知 |
| **容器编排** | Kubernetes (K8s) | Agent Pod弹性伸缩、LangGraph服务容器化 |
| **链路追踪** | OpenTelemetry + Jaeger | 跨Agent调用链追踪 |
| **监控告警** | Prometheus + Grafana | 系统指标、Agent运行监控 |
| **NER/RE** | 自研微调模型 / LLM函数调用 | 知识图谱构建的实体识别与关系抽取 |

### 部署架构

```
┌──────────────────────────────────────────────────────────────┐
│                     负载均衡层 (SLB/ALB)                       │
└──────────────┬──────────────────────────────┬────────────────┘
               │                              │
    ┌──────────▼──────────┐      ┌──────────▼──────────┐
    │   K8s集群 - 区域A    │      │   K8s集群 - 区域B    │
    │ ┌─────────────────┐ │      │ ┌─────────────────┐ │
    │ │ Ingress         │ │      │ │ Ingress         │ │
    │ ├─────────────────┤ │      │ ├─────────────────┤ │
    │ │ LangGraph       │ │      │ │ LangGraph       │ │
    │ │ Orchestrator    │ │      │ │ Orchestrator    │ │
    │ │ Pods (×N)       │ │      │ │ Pods (×N)       │ │
    │ ├─────────────────┤ │      │ ├─────────────────┤ │
    │ │ Agent Runtime   │ │      │ │ Agent Runtime   │ │
    │ │ Pods (×M,HPA)   │ │      │ │ Agent Pods(×M)  │ │
    │ ├─────────────────┤ │      │ ├─────────────────┤ │
    │ │ RAG Service     │ │      │ │ RAG Service     │ │
    │ │ Pods (×K)       │ │      │ │ Pods (×K)       │ │
    │ └─────────────────┘ │      │ └─────────────────┘ │
    └─────────────────────┘      └─────────────────────┘
               │                              │
    ┌──────────▼──────────────────────────────▼──────────────┐
    │                  AI原生数据层 (跨区域主从复制)             │
    │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
    │  │Milvus集群│ │Neo4j集群 │ │PG主从集群│ │Redis集群 │ │
    │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │
    │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
    │  │Mongo副本 │ │MinIO集群 │ │CK集群    │ │ES集群    │ │
    │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │
    └─────────────────────────────────────────────────────────┘
```

## **1.3 实现设计文档**

### 模块划分与依赖关系

系统划分为以下核心模块，模块间通过LangGraph的State传递和事件总线通信，不是传统API调用：

| 模块编号 | 模块名称 | 核心职责 | AI原生特征 | 对应SRS模块 |
|---------|---------|---------|-----------|------------|
| M-01 | 对话接入模块 | 对话框协议适配、WebSocket连接、对话状态管理 | 对话驱动一切，唯一入口 | 3.18 |
| M-02 | LangGraph编排引擎 | 主编排图管理、SubGraph注册与调度、State流转、条件路由 | AI原生编排，节点=能力，边=LLM路由 | 3.12 |
| M-03 | AI数字员工管理SubGraph | Agent创建/配置/权限/状态/学习进化/心跳/蒸馏 | Agent由AI自主管理，不是人工配置 | 3.1 |
| M-04 | 目标管理SubGraph | 目标创建/拆解推理/对齐校验/进度跟踪 | 拆解由LLM推理，不是规则分配 | 3.2 |
| M-05 | 流程推理SubGraph | 流程设计推理/执行/监控/异常处理 | 流程本身是LangGraph图，AI推理流转 | 3.3 |
| M-06 | 协作调度SubGraph | 任务拆分推理/Agent匹配/负载均衡/协作通信 | 分配由LLM推理，不是规则匹配 | 3.4 |
| M-07 | 工单管理SubGraph | 工单创建/状态流转/成果验证/归档 | 状态流转由LLM推理决定 | 3.5 |
| M-08 | RAG+知识图谱引擎 | 双路知识检索/融合/重排序/知识管理/蒸馏/外部采集 | 向量检索+图推理双路召回 | 3.6+3.13 |
| M-09 | 成本决策SubGraph | 预算配置/实时监控/预警/报表/优化建议 | 成本异常由AI推理决策处理 | 3.7 |
| M-10 | 多公司管理SubGraph | 公司创建/数据隔离/跨公司协作/统一管控 | 隔离策略由AI推理维护 | 3.8 |
| M-11 | 组织架构SubGraph | 架构可视化/层级关系/岗位配置/架构同步 | 架构变更由AI推理级联更新 | 3.10 |
| M-12 | 治理监督SubGraph | 全局监控/审批推理/决策记录/异常预警 | 异常检测和审批路由由LLM推理 | 3.9 |
| M-13 | 始祖数字员工模块 | 系统冷启动/安装/初始化/引导创建其他Agent | 系统冷启动核心，本身是LangGraph子图 | 3.11 |
| M-14 | 系统管理AI流程模块 | 配置变更/运维/扩容/备份/升级等系统管理 | 管理操作=AI流程+skill+tool，有工单/追溯/反思 | 3.16 |
| M-15 | AI可懂知识体系模块 | 系统知识语义化/知识入库/知识检索服务 | 系统自身知识以AI可理解形式存入知识库 | 3.14 |
| M-16 | 事件感知模块 | 事件总线管理/AI感知触发/心跳事件流 | 事件→AI感知，不是→传统handler | 3.15 |
| M-17 | 第三方Agent适配层 | 外部Agent框架接入/协议适配/能力发现/统一调度 | AgentAdapter统一适配MCP/ACP/HTTP协议 | 3.17 |

### RAG+知识图谱双路知识引擎详细设计

```
知识检索请求 (来自LangGraph知识检索Node)
    │
    ▼
Query理解与转换
  ┌──────────┐   ┌──────────┐   ┌──────────┐
  │Query     │──▶│Entity    │──▶│Query     │
  │Rewrite   │   │Extract   │   │Decompose │
  │(LLM改写) │   │(NER抽取) │   │(子查询分解)│
  └──────────┘   └──────────┘   └──────────┘
    │                              │
    ▼                              ▼
┌──────────────────────────┐    ┌──────────────────────────────────┐
│  Path-A: 语义检索路径     │    │  Path-B: 结构化推理路径          │
│  Embedding(BGE-M3)       │    │  实体/关系映射→Cypher构建        │
│  →Milvus向量检索(ANN)    │    │  →Neo4j图查询+图推理            │
│  →标量过滤(层级/租户)    │    │  →路径/关系推理结果             │
└──────────┬───────────────┘    └──────────┬───────────────────────┘
           │                                │
           └────────────┬───────────────────┘
                        ▼
               结果融合与重排序
  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
  │双路结果  │──▶│分数归一化│──▶│Reranker  │──▶│上下文    │
  │合并      │   │          │   │重排序    │   │窗口构建  │
  └──────────┘   └──────────┘   └──────────┘   └──────────┘
```

**知识写入一致性流程：**
```
知识写入请求
    → 内容分块(Chunking)
    → Embedding向量化 → 写入Milvus（带层级/租户标量字段）
    → NER实体识别 + RE关系抽取 → 写入Neo4j（更新图结构）
    → 写入PostgreSQL（知识条目元数据）
    → 发布知识变更事件 → 触发关联Agent感知
```

### AI原生核心流程设计

#### 人类指令处理流程（主编排图）

```
人类输入: "把集团Q3营收目标拆解到各子公司"
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ LangGraph 主编排图执行                                          │
│                                                                  │
│ 1. 指令理解Node: LLM解析 intent=目标拆解, entities=[Q3营收, 子公司]│
│ 2. 意图推理Node: LLM深度推理拆解策略                            │
│ 3. 上下文增强Node: RAG检索历史案例 + KG推理集团→子公司关系图     │
│ 4. 执行规划Node: LLM规划多步执行计划                            │
│ 5. Agent派发Node: AI推理选择目标管理SubGraph执行                 │
│ 6. 行动执行Node: 执行各步骤，调用对应SubGraph                    │
│ 7. 结果融合Node: LLM融合生成自然语言报告                        │
│ 8. 反思学习Node: 反思拆解方案合理性，记录经验                    │
│ 9. 蒸馏提炼Node: 提炼"集团营收按子公司规模比例拆解"→Skill       │
│ 10. 结果反馈Node: 返回拆解结果报告+目标树图+对齐校验结果         │
└─────────────────────────────────────────────────────────────────┘
```

#### 事件感知-推理-行动循环

```
系统事件 (如: AI Agent B心跳异常)
    → Kafka事件总线
    → LangGraph 事件感知编排图
    ├── 1. 感知Node: 解析事件类型、影响范围、严重度
    ├── 2. 推理Node: LLM推理事件影响与响应方案
    ├── 3. 规划Node: LLM生成响应计划
    ├── 4. 行动Node: 执行响应计划
    └── 5. 反思Node: 记录事件处理经验，更新知识库
```

---

# **2. 接口设计**

## **2.1 总体设计**

### AI原生接口设计原则

1. **对话即API**：人类唯一的接口就是自然语言对话，没有传统RESTful管理API供人类调用
2. **LLM解析指令**：指令解析是LLM任务，不是路由规则匹配
3. **Agent间通信**：Agent间通过LangGraph State传递和事件总线通信，不是HTTP调用
4. **Tool/Skill原生，不暴露传统REST API**：所有业务能力以LangGraph @tool装饰器形式暴露为原生Tool
5. **如有对外接口必须也是Tool形式**：如果必须有对外接口（如数据迁移导入），也应该是Tool的形式，由AI Agent调用

### 接口分层

```
┌─────────────────────────────────────────────────────────────┐
│                    接口分层架构                               │
│                                                               │
│  Layer 1: 人类对话接口（唯一外部接口）                        │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  WebSocket对话接口 → LangGraph主编排图 → AI推理执行   │   │
│  │  微信对话接口     → LangGraph主编排图 → AI推理执行   │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  Layer 2: LangGraph内部接口（State传递）                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  主编排图 → SubGraph调用 → Tool调用 → 结果回传        │   │
│  │  SubGraph间通过事件总线异步通信                        │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  Layer 3: Agent Tool接口（工具调用）                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  知识检索Tool │ 数据操作Tool │ 通知Tool │ 流程Tool   │   │
│  │  工单Tool     │ 成本Tool     │ 组织Tool │ 外部API Tool│   │
│  │  始祖Tool     │ 系统管理Tool │ AI可懂Tool│ 适配器Tool │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  Layer 4: 基础设施接口                                       │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Milvus向量检索 │ Neo4j图查询 │ PostgreSQL │ Redis   │   │
│  │  MongoDB        │ MinIO      │ Kafka      │ LLM API │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## **2.2 接口清单**

### 2.2.1 人类对话接口

| 接口编号 | 接口名称 | 协议 | 方向 | 描述 |
|---------|---------|------|------|------|
| D-01 | WEB对话连接 | WebSocket/WSS | 双向 | 人类通过WEB对话框与AI实时对话 |
| D-02 | 微信对话消息 | HTTPS (微信API) | 双向 | 人类通过微信对话框与AI对话 |
| D-03 | 对话历史查询 | WebSocket | 请求→响应 | 查询历史对话记录 |
| D-04 | 文件上传 | HTTP/Multipart | 请求→响应 | 通过对话框上传文件（培训资料等） |

**对话接口核心流程：**
```
人类输入自然语言
    → WebSocket/微信API接收
    → 对话状态管理（Redis存储对话上下文）
    → LangGraph主编排图.invoke(state)
    → AI感知-推理-规划-行动-反思循环
    → 结果以自然语言/图表/文件返回
```

### 2.2.2 LangGraph编排接口

| 接口编号 | 接口名称 | 类型 | 描述 |
|---------|---------|------|------|
| LG-01 | 主编排图.invoke | 同步 | 执行主编排图完整循环 |
| LG-02 | 主编排图.stream | 流式 | 流式执行，逐步返回推理过程 |
| LG-03 | SubGraph.invoke | 同步 | 调用子编排图（目标/流程/协作等） |
| LG-04 | SubGraph.stream | 流式 | 流式调用子编排图 |
| LG-05 | State.update | 同步 | 更新编排State |
| LG-06 | Condition.route | 同步 | LLM条件路由决策 |

### 2.2.3 Agent Tool接口

| 接口编号 | Tool名称 | 所属SubGraph | 描述 |
|---------|---------|-------------|------|
| T-01 | knowledge_search | 所有SubGraph | RAG+KG双路知识检索 |
| T-02 | goal_create | 目标管理 | 创建层级目标 |
| T-03 | goal_decompose | 目标管理 | AI推理拆解目标 |
| T-04 | goal_align_check | 目标管理 | 对齐校验 |
| T-05 | goal_track | 目标管理 | 进度跟踪与偏差预警 |
| T-06 | goal_adjust | 目标管理 | 目标调整与级联更新 |
| T-07 | process_design | 流程推理 | AI推理设计流程 |
| T-08 | process_execute | 流程推理 | 执行流程节点 |
| T-09 | task_decompose | 协作调度 | AI推理拆分任务 |
| T-10 | agent_assign | 协作调度 | AI推理分配Agent |
| T-11 | collaboration_chat | 协作调度 | Agent间协作通信 |
| T-12 | ticket_create | 工单管理 | 创建工单 |
| T-13 | ticket_update | 工单管理 | 更新工单状态 |
| T-14 | ticket_verify | 工单管理 | 成果验证 |
| T-15 | budget_check | 成本决策 | 预算检查与预警 |
| T-16 | cost_record | 成本决策 | 记录成本消耗 |
| T-17 | cost_report | 成本决策 | 生成成本报表 |
| T-18 | data_isolation | 多公司管理 | 数据隔离校验 |
| T-19 | cross_company_task | 多公司管理 | 跨公司协作任务 |
| T-20 | org_update | 组织架构 | 更新组织架构 |
| T-21 | org_sync | 组织架构 | 架构级联同步 |
| T-22 | approval_submit | 治理监督 | 提交审批事项 |
| T-23 | anomaly_detect | 治理监督 | 异常检测与预警 |
| T-24 | notify_user | 所有SubGraph | 通知人类用户 |
| T-25 | distill_knowledge | 蒸馏学习 | 知识蒸馏提炼 |
| T-26 | distill_to_skill | 蒸馏学习 | 蒸馏知识转化为AI Skill |
| T-27 | external_collect | 知识引擎 | 外部知识采集（缺失补全+需求预判） |
| T-28 | sys_install | 始祖数字员工 | 系统安装部署 |
| T-29 | sys_init_config | 始祖数字员工 | 系统初始化配置 |
| T-30 | sys_bootstrap_agent | 始祖数字员工 | 引导创建首个AI数字员工 |
| T-31 | sys_knowledge_seed | 始祖数字员工 | 种子知识入库（系统知识初始化） |
| T-32 | sys_health_check | 始祖数字员工 | 系统健康检查与就绪判定 |
| T-33 | sys_config_change | 系统管理AI流程 | 配置变更（AI推理+审批+执行+验证） |
| T-34 | sys_backup | 系统管理AI流程 | 数据备份（AI调度+验证+记录） |
| T-35 | sys_restore | 系统管理AI流程 | 数据恢复（AI规划+执行+验证） |
| T-36 | sys_scale | 系统管理AI流程 | 系统扩缩容（AI评估+执行+验证） |
| T-37 | sys_upgrade | 系统管理AI流程 | 系统升级（AI规划+灰度+验证+回滚） |
| T-38 | sys_inspect | 系统管理AI流程 | 系统巡检（AI巡检+诊断+建议） |
| T-39 | system_knowledge_read | AI可懂知识体系 | 读取系统知识（语义检索+图谱推理） |
| T-40 | system_knowledge_write | AI可懂知识体系 | 写入系统知识（AI可懂形式入库） |
| T-41 | system_knowledge_query | AI可懂知识体系 | 查询系统配置/规则/元数据（通过知识库） |
| T-42 | adapter_register | 第三方Agent适配 | 注册第三方Agent适配器 |
| T-43 | adapter_execute | 第三方Agent适配 | 执行第三方Agent任务 |
| T-44 | adapter_health_check | 第三方Agent适配 | 第三方Agent健康检查 |
| T-45 | agent_create | AI数字员工管理 | 创建AI数字员工（AI自主执行） |
| T-46 | agent_config | AI数字员工管理 | 配置AI数字员工能力/权限 |
| T-47 | agent_evolve | AI数字员工管理 | AI学习进化/反思/互训 |
| T-48 | heartbeat_monitor | AI数字员工管理 | 心跳监测与异常处理 |

### 2.2.4 RAG+知识图谱接口

| 接口编号 | 接口名称 | 描述 | 底层存储 |
|---------|---------|------|---------|
| KG-01 | semantic_search | 语义向量检索 | Milvus |
| KG-02 | graph_query | 知识图谱Cypher查询 | Neo4j |
| KG-03 | graph_reasoning | 图结构推理（路径/关系/聚合） | Neo4j |
| KG-04 | hybrid_search | 双路混合检索+重排序 | Milvus+Neo4j+Reranker |
| KG-05 | embedding_generate | 文本向量化 | Embedding Model |
| KG-06 | entity_extract | 实体识别与关系抽取 | NER/RE Model |
| KG-07 | knowledge_upsert | 知识条目写入（同步更新向量+图谱） | Milvus+Neo4j |
| KG-08 | knowledge_delete | 知识条目删除（同步清理向量+图谱） | Milvus+Neo4j |

### 2.2.5 事件感知接口

| 接口编号 | 接口名称 | 事件类型 | 描述 |
|---------|---------|---------|------|
| E-01 | heartbeat_event | Agent心跳 | AI Agent心跳上报，触发健康检查推理 |
| E-02 | task_status_event | 任务状态变更 | 任务完成/失败，触发后续推理 |
| E-03 | budget_alert_event | 预算预警 | 预算达到阈值，触发AI成本决策推理 |
| E-04 | anomaly_event | 异常事件 | 系统异常，触发AI异常处理推理 |
| E-05 | knowledge_change_event | 知识变更 | 知识库更新，触发关联Agent感知 |
| E-06 | org_change_event | 组织变更 | 架构调整，触发级联更新推理 |
| E-07 | approval_event | 审批事件 | 审批提交/完成，触发流程推进推理 |

---

# **4. 数据模型**

## **4.1 设计目标**

数据模型设计服务于AI原生架构：
- **向量数据**：知识条目的语义向量表示，存储于Milvus，支撑语义检索
- **图谱数据**：实体与关系的图结构，存储于Neo4j，支撑结构化推理
- **业务数据**：结构化业务实体，存储于PostgreSQL/MongoDB
- **Agent状态**：LangGraph State的持久化，存储于Redis+PostgreSQL
- **版本管理**：所有知识、配置变更需有版本快照和审计日志
- **审计追溯**：变更追溯链，任何变更可回溯到根触发源

## **4.2 模型实现**

### 4.2.1 AI数字员工

```typescript
interface AIAgent {
  id: string;                          // 全局唯一ID
  name: string;                        // 名称，1-100字符
  code: string;                        // 编号，系统自动生成，全局唯一
  level: '集团' | '公司' | '部门';     // 所属层级
  role: string;                        // 角色（执行员/协调员/分析师/管理员/自定义）
  capabilities: string[];              // 能力标签列表
  status: '启用' | '停用' | '注销';    // 状态
  
  // LangGraph相关
  subgraph_type: string;               // 关联的SubGraph类型
  tool_set: string[];                  // 工具集ID列表
  model_config: ModelConfig;           // LLM模型配置
  
  // 组织关系
  org_node_id: string;                 // 所属组织架构节点ID
  company_id: string;                  // 所属公司ID
  
  // 心跳
  heartbeat_interval: number;          // 心跳间隔（秒）
  last_heartbeat: timestamp;           // 最后心跳时间
  
  // 学习进化
  skill_versions: SkillVersion[];      // 技能版本轨迹
  memory_config: MemoryConfig;         // 记忆配置
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
  created_by: string;                  // 创建者（人类或AI Agent ID）
  version: number;                     // 版本号
}

interface ModelConfig {
  primary_model: string;               // 主模型（如gpt-4o）
  fallback_model: string;              // 备用模型
  temperature: number;                 // 温度参数
  max_tokens: number;                  // 最大token数
}

interface MemoryConfig {
  short_term_limit: number;            // 短期记忆容量
  long_term_enabled: boolean;          // 是否启用长期记忆
  episodic_enabled: boolean;           // 是否启用情景记忆
}

interface SkillVersion {
  version: string;
  skill_name: string;
  change_content: string;
  source: '自主学习' | '人类培训' | 'AI互训' | '反思进化' | '蒸馏提炼';
  timestamp: timestamp;
}
```

### 4.2.2 目标

```typescript
interface Goal {
  id: string;
  name: string;                        // 1-200字符
  description: string;                 // 最大2000字符
  target_value: number;                // 目标值
  current_value: number;               // 当前值（AI自动计算）
  level: '集团' | '公司' | '部门' | 'AI';  // 层级
  type: string;                        // 目标类型
  
  // 层级关系
  parent_goal_id: string | null;       // 上级目标ID
  child_goal_ids: string[];            // 下级目标ID列表
  
  // 对齐
  alignment_status: '对齐' | '偏差' | '未校验';
  alignment_deviation: number;         // 偏差百分比
  
  // 时间
  start_time: timestamp;
  end_time: timestamp;
  
  // 关联
  responsible_agent_id: string;        // 责任AI Agent ID
  org_node_id: string;                 // 所属组织节点
  company_id: string;
  
  progress: number;                    // 0-100，AI自动计算
  status: '草稿' | '执行中' | '已完成' | '已关闭';
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
  version: number;
}
```

### 4.2.3 工单

```typescript
interface Ticket {
  id: string;
  code: string;                        // 全局唯一编号，系统自动生成
  source: '人类指令' | 'AI决策' | '系统操作';
  type: '任务' | '审批' | '查询' | '通知';
  content: string;                     // 指令内容，最大10000字符
  
  // 执行
  executor_agent_id: string;           // 执行AI Agent ID
  result: string;                      // 执行成果
  
  // 关联
  goal_id: string | null;              // 关联目标ID
  process_id: string | null;           // 关联流程ID
  company_id: string;
  
  // LangGraph追踪
  graph_run_id: string;                // LangGraph执行Run ID
  execution_trace: ExecutionStep[];    // 执行轨迹
  
  status: '创建' | '执行中' | '待验证' | '已完成' | '归档';
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
}

interface ExecutionStep {
  node_name: string;                   // LangGraph节点名
  input_state: dict;                   // 输入State快照
  output_state: dict;                  // 输出State快照
  duration_ms: number;                 // 执行耗时
  timestamp: timestamp;
}
```

### 4.2.4 知识条目

```typescript
interface KnowledgeItem {
  id: string;
  title: string;                       // 1-200字符
  content: string;                     // 最大50000字符
  level: '集团' | '公司' | '部门' | '个人';
  
  // 分类标签
  tags: string[];
  category: string;
  
  // 向量与图谱关联
  vector_id: string;                   // Milvus中的向量ID
  graph_node_id: string;               // Neo4j中的节点ID
  
  // 版本管理
  version: number;                     // 版本号，初始1
  previous_version_id: string | null;
  change_reason: string;               // 变更原因
  
  // 来源
  source_type: '人工上传' | 'AI蒸馏' | '外部采集-缺失补全' | '外部采集-需求预判';
  creator_id: string;                  // 创建者（人类或AI）
  
  // 可见范围
  company_id: string | null;           // 公司级隔离
  department_id: string | null;        // 部门级隔离
  personal_id: string | null;          // 个人级隔离
  
  // 外部采集管理
  external_source: ExternalSource | null;
  
  // 蒸馏相关
  distilled_skill_id: string | null;   // 蒸馏转化的Skill ID
  
  status: '有效' | '待淘汰' | '已淘汰';
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
  changed_via_ticket: string;          // 变更关联工单ID
}

interface ExternalSource {
  channel: string;                     // 采集渠道
  original_url: string;                // 原始URL
  collect_time: timestamp;             // 采集时间
  validity_expires: timestamp | null;  // 有效性过期时间
  copyright_info: string;              // 版权信息
}
```

### 4.2.5 预算

```typescript
interface Budget {
  id: string;
  level: '集团' | '公司' | '部门' | 'AI';
  type: string;                        // 预算类型（人力/API调用/资源等）
  total_amount: number;                // 总额
  used_amount: number;                 // 已用额度（AI自动累加）
  alert_threshold: number;             // 预警阈值，0-100%，默认80%
  over_limit_policy: '预警' | '阻断';  // 超限策略
  
  org_node_id: string;                 // 所属组织节点
  company_id: string;
  
  // 生效周期
  period_start: timestamp;
  period_end: timestamp;
  
  // LLM调用成本追踪
  llm_cost_tracking: LLMCostTracking;
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
  version: number;
}

interface LLMCostTracking {
  total_tokens: number;                // 总token消耗
  total_api_calls: number;             // 总API调用次数
  model_breakdown: Map<string, number>; // 按模型分成本
}
```

### 4.2.6 对话状态

```typescript
interface DialogState {
  dialog_id: string;
  user_id: string;
  channel: 'WEB' | '微信';
  
  // LangGraph状态
  master_state: MasterState;           // 主编排图State快照
  current_run_id: string | null;       // 当前执行的Run ID
  
  // 对话上下文
  messages: DialogMessage[];           // 对话消息列表
  context: DialogContext;              // 上下文信息
  
  created_at: timestamp;
  updated_at: timestamp;
}

interface DialogMessage {
  role: 'human' | 'ai' | 'system';
  content: string;
  attachments: Attachment[];
  timestamp: timestamp;
}

interface DialogContext {
  company_id: string;
  agent_id: string | null;             // 当前对话关联的AI Agent
  pending_approval: string | null;     // 待审批事项ID
  active_subgraph: string | null;      // 当前活跃的SubGraph
}
```

### 4.2.7 组织架构

```typescript
interface OrgNode {
  id: string;
  name: string;                        // 1-200字符
  level: '集团' | '公司' | '部门';
  parent_id: string | null;            // 上级节点
  
  // 岗位与人员
  positions: Position[];
  human_members: string[];             // 人类员工ID列表
  agent_members: string[];             // AI Agent ID列表
  
  company_id: string | null;           // 所属公司（集团级为null）
  status: '启用' | '停用';
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
  version: number;
}

interface Position {
  name: string;
  responsibilities: string[];
  permission_scope: string[];          // 权限范围
}
```

### 4.2.8 始祖数字员工 (Progenitor Agent)

```typescript
interface ProgenitorAgent {
  id: string;                          // 固定为 "progenitor-001"
  name: string;                        // "始祖数字员工"
  status: '安装中' | '初始化中' | '引导中' | '就绪' | '异常';
  
  // LangGraph子图
  subgraph_type: 'progenitor';         // 固定类型
  tool_set: string[];                  // 专属Tool列表
  
  // 冷启动状态
  bootstrap_phase: BootstrapPhase;
  install_progress: InstallProgress;
  init_config: SystemInitConfig;
  created_agents: string[];            // 已引导创建的Agent ID列表
  system_knowledge_seeded: boolean;    // 系统知识是否已初始化入库
  
  // 心跳
  heartbeat_interval: number;          // 默认30秒
  last_heartbeat: timestamp;
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
}

interface BootstrapPhase {
  current: '环境检测' | '依赖安装' | '系统初始化' | '知识库初始化' | '创建首个管理Agent' | '引导配置' | '就绪';
  completed_steps: string[];
  failed_steps: string[];
  retry_count: number;                 // 当前步骤重试次数
  max_retry: number;                   // 最大重试次数，默认3
}

interface InstallProgress {
  total_steps: number;
  completed_steps: number;
  current_step: string;
  step_details: Map<string, StepResult>;
}

interface SystemInitConfig {
  db_connection: DBConnectionConfig;
  milvus_config: MilvusConfig;
  neo4j_config: Neo4jConfig;
  redis_config: RedisConfig;
  kafka_config: KafkaConfig;
  llm_config: LLMInitConfig;
  tenant_mode: '单租户' | '多租户';
  default_language: 'zh-CN' | 'en-US';
  admin_user_id: string;               // 首个治理层用户ID
  company_name: string;                // 首个公司名称
}

interface StepResult {
  status: '成功' | '失败' | '跳过';
  message: string;
  duration_ms: number;
  timestamp: timestamp;
}
```

### 4.2.9 系统知识条目 (AI可懂知识体系)

```typescript
interface SystemKnowledge {
  id: string;
  knowledge_type: 'SystemConfig' | 'BusinessRule' | 'FlowDefinition' | 'MetaSchema' | 'ProgenitorState' | 'SysMgmtRecord';
  
  // AI可懂表示（三态表示）
  semantic_repr: string;               // 自然语言语义表示（AI可直接理解）
  structured_repr: string;             // 结构化表示（JSON/YAML，AI可解析）
  graph_repr: string;                  // 图谱表示（Cypher/三元组，AI可推理）
  
  // 知识库关联
  vector_id: string;                   // Milvus向量ID（语义检索）
  graph_node_id: string;               // Neo4j节点ID（图谱推理）
  
  // 版本与变更
  version: number;
  previous_version_id: string | null;
  change_reason: string;               // 变更原因（AI推理生成）
  changed_by: string;                  // 变更执行者（Agent ID或"progenitor"）
  changed_via_ticket: string;          // 变更工单ID（系统管理操作都有工单）
  
  // 依赖关系
  depends_on: string[];                // 依赖的其他系统知识ID
  depended_by: string[];               // 被哪些知识依赖
  
  // 生命周期
  status: '有效' | '待废弃' | '已废弃';
  effective_from: timestamp;
  effective_to: timestamp | null;
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
}
```

### 4.2.10 系统管理操作记录

```typescript
interface SysMgmtRecord {
  id: string;
  operation: '配置变更' | '运维' | '扩容' | '备份' | '恢复' | '升级' | '巡检';
  target_component: string;            // 操作目标（如"PostgreSQL"/"Agent-Pool"/"Milvus"）
  
  // 执行信息
  executor_agent_id: string;           // 执行Agent ID
  operation_plan: string;              // AI推理的操作计划（自然语言）
  execution_trace: ExecutionStep[];    // 执行轨迹
  
  // 工单关联（系统管理操作必须有工单）
  ticket_id: string;
  ticket_code: string;
  
  // 审批信息
  approval_status: '无需审批' | '待审批' | '已批准' | '已拒绝';
  approved_by: string | null;          // 审批人（人类用户ID）
  
  // 验证与反思
  verification_result: '通过' | '失败' | '待验证';
  reflection: string;                  // AI反思报告
  
  // 影响范围
  affected_components: string[];
  risk_level: '低' | '中' | '高';
  
  status: '规划中' | '执行中' | '验证中' | '已完成' | '已回滚' | '已失败';
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
  version: number;
}
```

### 4.2.11 审计日志与版本管理

```typescript
// 全局变更审计日志（不可篡改）
interface AuditLog {
  id: string;
  entity_type: string;                 // 变更实体类型（Agent/Goal/Knowledge/SystemKnowledge/SysMgmt/...）
  entity_id: string;                   // 变更实体ID
  action: 'create' | 'update' | 'delete' | 'status_change';
  
  // 变更内容
  before_snapshot: string;             // 变更前快照（JSON）
  after_snapshot: string;              // 变更后快照（JSON）
  diff: string;                        // 差异（JSON Patch）
  
  // 触发源
  trigger_source: '人类指令' | 'AI决策' | '系统操作' | '事件触发';
  trigger_user_id: string | null;      // 人类用户ID
  trigger_agent_id: string | null;     // AI Agent ID
  trigger_ticket_id: string;           // 关联工单ID
  
  // 追溯链
  parent_audit_id: string | null;      // 父变更ID（形成追溯链）
  trace_chain_root: string;            // 追溯链根ID（可回溯到最初的触发源）
  
  timestamp: timestamp;
}

// 版本快照
interface VersionSnapshot {
  id: string;
  entity_type: string;
  entity_id: string;
  version: number;
  snapshot: string;                    // 完整快照（JSON）
  diff_from_previous: string;          // 与上一版本的差異
  change_reason: string;
  changed_by: string;                  // 变更执行者
  changed_via_ticket: string;          // 关联工单ID
  created_at: timestamp;
}
```

### 4.2.12 向量数据模型（Milvus Collection）

```python
# Milvus Collection: knowledge_vectors
knowledge_vectors = Collection(
    name="knowledge_vectors",
    schema=[
        FieldSchema(name="id", dtype=DataType.VARCHAR, max_length=36, is_primary=True),
        FieldSchema(name="knowledge_id", dtype=DataType.VARCHAR, max_length=36),     # 关联KnowledgeItem.id
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),        # BGE-M3向量维度
        FieldSchema(name="level", dtype=DataType.VARCHAR, max_length=10),            # 集团/公司/部门/个人
        FieldSchema(name="company_id", dtype=DataType.VARCHAR, max_length=36),       # 租户隔离
        FieldSchema(name="department_id", dtype=DataType.VARCHAR, max_length=36),
        FieldSchema(name="source_type", dtype=DataType.VARCHAR, max_length=20),
        FieldSchema(name="created_at", dtype=DataType.INT64),                        # 时间戳
    ],
    index=IndexType.IVFFLAT,     # 向量索引类型
    metric_type=MetricType.COSINE  # 余弦相似度
)
```

### 4.2.13 知识图谱模型（Neo4j）

```cypher
// 核心节点标签
(:Group {id, name})                    // 集团
(:Company {id, name, status})          // 公司
(:Department {id, name, status})       // 部门
(:AIAgent {id, name, role, status})    // AI数字员工
(:Human {id, name})                    // 人类员工
(:Goal {id, name, level, status})      // 目标
(:Process {id, name, status})          // 流程
(:Ticket {id, code, status})           // 工单
(:Knowledge {id, title, level})        // 知识条目
(:Skill {id, name, version})           // 技能
(:Budget {id, level, type})            // 预算

// 核心关系类型
(:Group)-[:CONTAINS]->(:Company)
(:Company)-[:CONTAINS]->(:Department)
(:Department)-[:HAS_POSITION]->(:Position)
(:Department)-[:HAS_AGENT]->(:AIAgent)
(:Department)-[:HAS_HUMAN]->(:Human)
(:AIAgent)-[:HAS_SKILL]->(:Skill)
(:AIAgent)-[:EXECUTES]->(:Process)
(:AIAgent)-[:HANDLES]->(:Ticket)
(:Company)-[:HAS_GOAL]->(:Goal)
(:Goal)-[:DECOMPOSED_TO]->(:Goal)
(:Ticket)-[:RELATES_TO]->(:Goal)
(:Knowledge)-[:SUPPORTS]->(:Goal)
(:Knowledge)-[:USED_BY]->(:Process)
(:Knowledge)-[:CITED_BY]->(:Ticket)
(:AIAgent)-[:LEARNS_FROM]->(:Knowledge)

// 系统知识图谱节点（AI可懂知识体系）
(:SystemConfig {id, name, config_type, value_repr})
(:BusinessRule {id, name, rule_type, condition_repr})
(:FlowDefinition {id, name, flow_type, graph_def})
(:MetaSchema {id, name, entity_type, schema_repr})
(:ProgenitorState {id, phase, status})
(:SysMgmtRecord {id, operation, status, ticket_id})

// 系统知识关系
(:SystemConfig)-[:GOVERNED_BY]->(:BusinessRule)
(:FlowDefinition)-[:ENFORCES]->(:BusinessRule)
(:AIAgent)-[:FOLLOWS]->(:BusinessRule)
(:SysMgmtRecord)-[:MODIFIES]->(:SystemConfig)
(:SysMgmtRecord)-[:TRIGGERED_BY]->(:Event)
(:ProgenitorState)-[:CREATED]->(:AIAgent)
(:ProgenitorState)-[:SEEDED]->(:Knowledge)
```

### 4.2.14 Agent适配器模型

```typescript
interface AgentAdapterRecord {
  id: string;                          // Aeternova内唯一ID
  name: string;
  protocol: 'MCP' | 'ACP' | 'HTTP';   // 接入协议
  agent_type: string;                  // OpenClaw/Hermes/Custom
  endpoint: string;                    // 连接端点
  capabilities: string[];              // 能力标签列表
  status: '启用' | '停用' | '注销';
  
  // 心跳
  heartbeat_interval: number;
  last_heartbeat: timestamp;
  
  // 审计
  created_at: timestamp;
  updated_at: timestamp;
  version: number;
}
```
