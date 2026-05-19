# Aeternova｜恒衍——AI原生集团公司管理系统 编码任务规划

---

## 里程碑总览

| 里程碑 | 阶段 | 核心目标 | 预估工期 | 关键交付物 |
|--------|------|---------|---------|-----------|
| M0 | Phase 0: 始祖员工冷启动 | 系统可冷启动并接受人类指令 | 3-4周 | 始祖数字员工就绪，系统初始化完成 |
| M1 | Phase 1: 核心框架 | LangGraph编排+对话驱动+Agent运行时+单路RAG | 6-8周 | 人类可通过对话框下达基本指令 |
| M2 | Phase 2: 核心业务 | 双路知识引擎+目标/流程/工单/成本等核心SubGraph | 8-10周 | 核心业务流程AI自主运行 |
| M3 | Phase 3: 高级特性 | 多Agent协作+事件感知+治理监督+系统管理AI流程化 | 6-8周 | 系统具备自主感知推理能力 |
| M4 | Phase 4: 优化完善 | 自主进化+蒸馏学习+成本优化+性能调优 | 4-6周 | 系统可持续自主进化运行 |
| M5 | Phase 5: 生态扩展 | 第三方Agent适配层+协议扩展+能力发现+统一调度 | 4-6周 | 可接入OpenClaw/Hermes等外部Agent |

**总计预估：31-42周**

---

## M0: Phase 0 — 始祖数字员工冷启动

> **里程碑目标**：始祖Agent就绪，系统可接受人类指令
> **依赖**：无（系统首个里程碑）
> **预估工期**：3-4周

### 1. 项目脚手架与基础环境搭建

- [ ] 初始化项目仓库，建立Python后端（LangGraph编排层）+ Vue 3前端（WEB对话框）的Monorepo结构
  - 后端：`backend/` 目录，Python 3.11+，Poetry依赖管理
  - 前端：`frontend/` 目录，Vue 3 + TypeScript + Vite + Element Plus
  - 共享：`shared/` 目录，TypeScript类型定义（与设计文档数据模型对齐）
  - 优先级：P0 | 预估：4h

- [ ] 搭建基础设施Docker Compose开发环境
  - PostgreSQL (Citus) + MongoDB + Redis + Kafka + MinIO 配置
  - Milvus 2.x + Neo4j 5.x + ClickHouse + Elasticsearch 配置
  - 优先级：P0 | 预估：6h

- [ ] 配置K8s开发集群与基础Helm Charts
  - LangGraph Orchestrator Deployment + HPA
  - Agent Runtime Pod Deployment + HPA
  - RAG Service Deployment
  - 优先级：P1 | 预估：6h

### 2. 始祖数字员工（Progenitor Agent）LangGraph子图

- [ ] 定义ProgenitorState数据结构（`backend/agents/progenitor/state.py`）
  - 冷启动阶段、安装进度、初始化配置、种子知识计划、Agent创建计划、健康状态、工单追溯等字段
  - 与设计文档4.2.8 ProgenitorAgent / BootstrapPhase / InstallProgress / SystemInitConfig对齐
  - 优先级：P0 | 预估：3h

- [ ] 实现环境检测Node（`backend/agents/progenitor/nodes/env_check.py`）
  - 检测OS/Python/Docker/K8s/网络/磁盘/内存等环境
  - 调用sys_health_check Tool
  - 优先级：P0 | 预估：4h

- [ ] 实现依赖安装Node（`backend/agents/progenitor/nodes/dependency_install.py`）
  - AI推理依赖列表，自主安装缺失组件
  - 失败自动重试（max_retry=3）
  - 调用sys_install Tool
  - 优先级：P0 | 预估：6h

- [ ] 实现系统初始化Node（`backend/agents/progenitor/nodes/system_init.py`）
  - AI推理最优配置参数
  - 初始化数据库/缓存/消息队列连接
  - 调用sys_init_config Tool
  - 优先级：P0 | 预估：6h

- [ ] 实现种子知识入库Node（`backend/agents/progenitor/nodes/knowledge_seed.py`）
  - 将系统配置/元数据/业务规则以AI可懂三重表示（语义+结构化+图谱）写入Milvus+Neo4j+PostgreSQL
  - 调用sys_knowledge_seed Tool + system_knowledge_write Tool
  - 优先级：P0 | 预估：8h

- [ ] 实现知识验证Node（`backend/agents/progenitor/nodes/knowledge_verify.py`）
  - 验证已入库种子知识是否可通过RAG+KG正确检索
  - 调用system_knowledge_read Tool
  - 优先级：P0 | 预估：4h

- [ ] 实现创建首个Agent Node（`backend/agents/progenitor/nodes/bootstrap_agent.py`）
  - 按预设模板创建首个治理层管理Agent
  - 调用sys_bootstrap_agent Tool
  - 优先级：P0 | 预估：6h

- [ ] 实现引导配置Node（`backend/agents/progenitor/nodes/guide_config.py`）
  - 引导人类通过对话框完成初始配置（公司名/管理员等）
  - 优先级：P0 | 预估：4h

- [ ] 实现健康检查与就绪通知Node（`backend/agents/progenitor/nodes/health_check.py`）
  - 全面系统健康检查，确认各组件就绪
  - 通知人类系统冷启动完成
  - 优先级：P0 | 预估：4h

- [ ] 实现错误恢复Node（`backend/agents/progenitor/nodes/error_recovery.py`）
  - AI推理错误原因，自主尝试恢复，失败则通知人类
  - 优先级：P1 | 预估：4h

- [ ] 组装Progenitor SubGraph，定义条件边路由（`backend/agents/progenitor/graph.py`）
  - route_after_env_check / route_after_install / route_after_init / route_after_knowledge_seed / route_after_bootstrap
  - 所有路由决策由LLM推理完成
  - 优先级：P0 | 预估：6h

### 3. 始祖数字员工专属Tool实现

- [ ] 实现sys_install Tool（`backend/tools/sys_install.py`）
  - 安装系统组件（PostgreSQL/Milvus/Neo4j/Kafka/Redis等）
  - 优先级：P0 | 预估：4h

- [ ] 实现sys_init_config Tool（`backend/tools/sys_init_config.py`）
  - 初始化系统配置（database/llm/knowledge/auth/system）
  - 优先级：P0 | 预估：4h

- [ ] 实现sys_bootstrap_agent Tool（`backend/tools/sys_bootstrap_agent.py`）
  - 引导创建AI数字员工（按模板创建Agent实例）
  - 优先级：P0 | 预估：4h

- [ ] 实现sys_knowledge_seed Tool（`backend/tools/sys_knowledge_seed.py`）
  - 种子知识入库（AI可懂三重表示写入）
  - 优先级：P0 | 预估：6h

- [ ] 实现sys_health_check Tool（`backend/tools/sys_health_check.py`）
  - 系统健康检查与就绪判定
  - 优先级：P0 | 预估：3h

### 4. M0验收标准

- [ ] 始祖数字员工可完成完整冷启动流程（环境检测→依赖安装→系统初始化→种子知识入库→创建首个管理Agent→就绪）
- [ ] 冷启动完成后系统可接受人类通过对话框下达的指令
- [ ] 种子知识可通过RAG+KG正确检索
- [ ] 冷启动异常时可自主恢复或通知人类
- [ ] 冷启动全流程有工单追溯记录

---

## M1: Phase 1 — 核心框架

> **里程碑目标**：LangGraph主编排图+对话驱动+Agent运行时+单路RAG，人类可通过对话框下达基本指令
> **依赖**：M0完成
> **预估工期**：6-8周

### 5. 对话接入层（Dialog Access Layer）

- [ ] 实现WEB对话框WebSocket服务（`backend/dialog/websocket_server.py`）
  - WebSocket/WSS双向通信
  - 对话状态管理（Redis存储对话上下文）
  - 流式响应支持（SSE/WebSocket流式）
  - 优先级：P0 | 预估：8h

- [ ] 实现微信对话框接入适配（`backend/dialog/wechat_adapter.py`）
  - 微信API消息接收与响应
  - 消息格式转换（微信消息→系统指令→微信回复）
  - 优先级：P1 | 预估：6h

- [ ] 实现对话状态管理器（`backend/dialog/state_manager.py`）
  - DialogState数据结构实现（对话ID/用户ID/渠道/LangGraph State快照/消息列表/上下文）
  - Redis持久化与缓存策略
  - 优先级：P0 | 预估：6h

- [ ] 实现文件上传处理（`backend/dialog/file_handler.py`）
  - HTTP/Multipart文件接收
  - MinIO对象存储写入
  - 文件大小限制（≥100MB支持）与格式校验
  - 优先级：P1 | 预估：4h

- [ ] 实现WEB对话框前端界面（`frontend/`）
  - Vue 3 + TypeScript + Element Plus对话框组件
  - 自然语言输入框+消息展示区（文本/图表/文件渲染）
  - WebSocket连接管理与断线重连
  - 新用户引导式交互（上手时间≤10分钟）
  - 中英文双语支持（i18n）
  - 优先级：P0 | 预估：16h

### 6. LangGraph主编排图（Master Orchestrator Graph）

- [ ] 定义MasterState数据结构（`backend/orchestrator/master_state.py`）
  - 对话上下文/LLM推理结果/知识检索结果/执行规划/执行结果/反思学习/系统上下文
  - 与设计文档1.2 MasterState对齐
  - 优先级：P0 | 预估：4h

- [ ] 实现指令理解Node（`backend/orchestrator/nodes/intent_understand.py`）
  - LLM解析人类自然语言指令，提取意图、实体、约束条件
  - 意图分类Prompt模板设计
  - 置信度评估
  - 优先级：P0 | 预估：8h

- [ ] 实现意图推理Node（`backend/orchestrator/nodes/intent_reasoning.py`）
  - LLM深度推理指令深层意图，处理模糊/多义指令
  - 思维链（CoT）推理
  - 多轮对话确认（置信度低时触发）
  - 优先级：P0 | 预估：8h

- [ ] 实现上下文增强Node（`backend/orchestrator/nodes/context_enhance.py`）
  - RAG单路语义检索增强上下文
  - 业务背景填充
  - 优先级：P0 | 预估：6h

- [ ] 实现执行规划Node（`backend/orchestrator/nodes/execution_planning.py`）
  - LLM生成多步执行计划
  - 确定调用哪些SubGraph和Tool
  - 规划Prompt模板设计
  - 优先级：P0 | 预估：8h

- [ ] 实现Agent派发Node（`backend/orchestrator/nodes/agent_dispatch.py`）
  - AI自主选择最合适的Agent执行
  - 负载评估+能力匹配推理
  - 优先级：P0 | 预估：6h

- [ ] 实现行动执行Node（`backend/orchestrator/nodes/action_execute.py`）
  - 调用SubGraph或Tool执行具体动作
  - 执行结果收集
  - 优先级：P0 | 预估：6h

- [ ] 实现结果融合Node（`backend/orchestrator/nodes/result_fusion.py`）
  - LLM融合多源结果，生成连贯自然语言响应
  - 支持文本/图表/文件多种输出格式
  - 优先级：P0 | 预估：6h

- [ ] 实现反思学习Node（`backend/orchestrator/nodes/reflection.py`）
  - 执行后自动反思，提取经验教训
  - 反思报告生成
  - 优先级：P1 | 预估：6h

- [ ] 实现蒸馏提炼Node（`backend/orchestrator/nodes/distillation.py`）
  - 从执行过程中提炼可复用知识
  - LLM结构化抽取
  - 优先级：P1 | 预估：6h

- [ ] 实现状态更新Node（`backend/orchestrator/nodes/state_update.py`）
  - 更新Agent State、工单、目标进度
  - State管理Tool调用
  - 优先级：P0 | 预估：4h

- [ ] 实现结果反馈Node（`backend/orchestrator/nodes/result_feedback.py`）
  - 生成自然语言/图表/文件形式的结果
  - 推送至对话框
  - 优先级：P0 | 预估：4h

- [ ] 组装主编排图，定义LLM条件边路由（`backend/orchestrator/master_graph.py`）
  - route_after_intent / route_after_planning / route_after_execution
  - 所有路由决策由LLM推理完成，不是if-else规则
  - 优先级：P0 | 预估：8h

### 7. AI Agent基础运行时

- [ ] 实现Agent Pod运行时框架（`backend/agent_runtime/pod.py`）
  - 每个Agent Pod = LangGraph子图 + 工具集 + 记忆 + 状态
  - 感知-推理-规划-行动-反思循环
  - 优先级：P0 | 预估：10h

- [ ] 实现Agent记忆系统（`backend/agent_runtime/memory/`）
  - 短期记忆（Redis缓存，当前对话上下文）
  - 长期记忆（PostgreSQL持久化，历史经验）
  - 情景记忆（MongoDB，任务执行轨迹）
  - 优先级：P0 | 预估：8h

- [ ] 实现Agent Tool注册与调用机制（`backend/agent_runtime/tool_registry.py`）
  - LangGraph @tool装饰器注册
  - Tool发现与动态加载
  - Tool调用日志记录
  - 优先级：P0 | 预估：6h

- [ ] 实现Agent心跳上报与状态同步（`backend/agent_runtime/heartbeat.py`）
  - 定时心跳上报（默认30秒间隔）
  - 心跳事件发布至Kafka
  - Agent状态缓存至Redis
  - 优先级：P0 | 预估：6h

### 8. RAG单路知识引擎（Phase 1）

- [ ] 实现Embedding向量化服务（`backend/knowledge/embedding_service.py`）
  - BGE-M3 / text-embedding-3-large模型接入
  - 批量向量化与增量向量化
  - 优先级：P0 | 预估：6h

- [ ] 实现Milvus向量检索服务（`backend/knowledge/vector_search.py`）
  - Collection管理（knowledge_vectors）
  - 语义相似度检索（ANN）
  - 标量过滤（层级/租户/来源类型）
  - 混合检索
  - 优先级：P0 | 预估：8h

- [ ] 实现知识条目CRUD服务（`backend/knowledge/knowledge_service.py`）
  - 知识写入：内容分块→Embedding→写入Milvus+PostgreSQL
  - 知识更新与版本管理
  - 知识删除（同步清理向量）
  - 层级权限校验
  - 优先级：P0 | 预估：8h

- [ ] 实现knowledge_search Tool（`backend/tools/knowledge_search.py`）
  - RAG语义检索Tool，供所有SubGraph调用
  - Query改写+语义检索+上下文窗口构建
  - 优先级：P0 | 预估：4h

### 9. AI可懂知识体系（Phase 1基础）

- [ ] 实现系统知识写入服务（`backend/knowledge/system_knowledge_service.py`）
  - system_knowledge_write Tool：AI可懂形式入库（语义+结构化+图谱三重表示）
  - system_knowledge_read Tool：读取系统知识（语义检索+图谱推理）
  - system_knowledge_query Tool：查询系统配置/规则/元数据
  - 优先级：P0 | 预估：8h

- [ ] 实现系统知识版本管理（`backend/knowledge/system_knowledge_version.py`）
  - 版本号管理，变更原因记录
  - 依赖关系追踪（depends_on / depended_by）
  - 变更工单关联
  - 优先级：P1 | 预估：6h

### 10. 数据模型与持久化层

- [ ] 实现PostgreSQL数据模型与迁移（`backend/models/`）
  - AIAgent / Goal / Ticket / KnowledgeItem / Budget / OrgNode / Company / DialogState 等核心表
  - Row-Level Security (RLS) 多租户数据隔离
  - Alembic迁移管理
  - 优先级：P0 | 预估：10h

- [ ] 实现MongoDB文档模型（`backend/models/mongo/`）
  - 工单详情/流程定义/Agent记忆等文档数据Collection
  - 优先级：P0 | 预估：4h

- [ ] 实现Neo4j知识图谱基础Schema（`backend/models/neo4j/`）
  - 核心节点标签与关系类型初始化
  - 与设计文档4.2.12对齐
  - 优先级：P1 | 预估：6h

### 11. 通用Tool实现

- [ ] 实现ticket_create / ticket_update Tool（`backend/tools/ticket.py`）
  - 工单自动创建与状态更新
  - LangGraph执行轨迹关联
  - 优先级：P0 | 预估：6h

- [ ] 实现notify_user Tool（`backend/tools/notify_user.py`）
  - 对话框消息推送
  - 微信/邮件/短信通知通道
  - 优先级：P0 | 预估：4h

- [ ] 实现org_update Tool（`backend/tools/org_update.py`）
  - 组织架构更新
  - 优先级：P1 | 预估：4h

- [ ] 实现data_isolation Tool（`backend/tools/data_isolation.py`）
  - 数据隔离校验
  - 优先级：P0 | 预估：4h

### 12. M1验收标准

- [ ] 人类可通过WEB对话框输入自然语言指令，AI自动解析意图并执行
- [ ] 主编排图完整循环可运行（指令理解→意图推理→上下文增强→执行规划→行动执行→结果反馈）
- [ ] AI Agent可独立运行LangGraph子图，完成感知-推理-行动-反思循环
- [ ] RAG语义检索可用，知识条目可写入和检索
- [ ] 工单自动创建，全链路可追溯
- [ ] 系统知识以AI可懂形式存入知识库，可通过语义检索访问
- [ ] 对话框响应时间≤1秒（简单指令）

---

## M2: Phase 2 — 核心业务

> **里程碑目标**：双路知识引擎+目标/流程/工单/成本等核心SubGraph全部可用，核心业务流程AI自主运行
> **依赖**：M1完成
> **预估工期**：8-10周

### 13. 双路知识引擎（RAG+知识图谱）

- [ ] 实现Query理解与转换（`backend/knowledge/query_transform.py`）
  - LLM Query改写（QueryRewrite）
  - NER实体抽取
  - 子查询分解（QueryDecompose）
  - 优先级：P0 | 预估：8h

- [ ] 实现知识图谱构建服务（`backend/knowledge/graph_builder.py`）
  - NER实体识别+RE关系抽取（自研微调模型/LLM函数调用）
  - 图结构写入Neo4j
  - 与设计文档3.3知识图谱Schema对齐
  - 优先级：P0 | 预估：10h

- [ ] 实现知识图谱Cypher查询服务（`backend/knowledge/graph_query.py`）
  - graph_query：Cypher查询执行
  - graph_reasoning：图结构推理（路径/关系/聚合）
  - 优先级：P0 | 预估：8h

- [ ] 实现双路混合检索+重排序（`backend/knowledge/hybrid_search.py`）
  - Path-A：Milvus语义检索
  - Path-B：Neo4j图推理
  - 双路结果融合+分数归一化
  - BGE-Reranker-v2-M3 / Cohere Rerank重排序
  - 上下文窗口构建
  - 优先级：P0 | 预估：10h

- [ ] 实现知识写入双路同步（`backend/knowledge/knowledge_sync_writer.py`）
  - 内容分块→Embedding→Milvus写入
  - NER+RE→Neo4j写入
  - PostgreSQL元数据写入
  - 发布知识变更事件→Kafka
  - 优先级：P0 | 预估：8h

- [ ] 升级knowledge_search Tool为双路检索
  - hybrid_search替换单路semantic_search
  - 优先级：P0 | 预估：4h

### 14. 知识库分级管理与外部采集

- [ ] 实现知识库分级权限服务（`backend/knowledge/knowledge_acl.py`）
  - 集团/公司/部门/个人四级可见范围控制
  - 上级对下级可见，下级对上级不可见
  - 编辑/查看权限管控
  - 优先级：P0 | 预估：6h

- [ ] 实现知识版本管理与回滚（`backend/knowledge/knowledge_version.py`）
  - 历史版本保留
  - 按人类指令回滚
  - 更新日志记录
  - 优先级：P0 | 预估：6h

- [ ] 实现AI智能推荐服务（`backend/knowledge/knowledge_recommend.py`）
  - 根据任务上下文自动推荐相关知识
  - 知识引用关联（工单/任务/流程中引用知识库内容）
  - 优先级：P1 | 预估：6h

- [ ] 实现外部知识缺失补全采集（`backend/knowledge/external_collect_missing.py`）
  - 缺失知识识别（高频未命中/工单反馈/目标关联需求）
  - 定时采集任务（每小时触发）
  - 外部渠道管控（合规渠道白名单）
  - 内容筛选整理+合规校验
  - 精准分享机制
  - 采集日志管理
  - 优先级：P1 | 预估：10h

- [ ] 实现外部知识需求预判采集（`backend/knowledge/external_collect_predict.py`）
  - 需求预判逻辑（目标分析/流程趋势/历史数据/行业动态）
  - 差异化采集频率配置
  - 内容整理入库+合规审核
  - 预判效果评估
  - 优先级：P2 | 预估：8h

- [ ] 实现外部采集知识管理闭环（`backend/knowledge/external_knowledge_lifecycle.py`）
  - 来源标注与关联
  - 定期更新与校验（每季度有效性校验）
  - 权限与合规管控（版权/授权范围/使用期限）
  - 价值分析与低价值淘汰
  - 优先级：P1 | 预估：8h

- [ ] 实现external_collect Tool
  - 优先级：P1 | 预估：4h

### 15. 目标管理SubGraph

- [ ] 定义GoalState数据结构（`backend/agents/goal/state.py`）
  - 目标层级/父子关系/对齐状态/拆解计划
  - 与设计文档1.2 GoalState对齐
  - 优先级：P0 | 预估：3h

- [ ] 实现目标创建Node（`backend/agents/goal/nodes/goal_create.py`）
  - AI按人类指令自主创建层级目标
  - 目标类型库管理
  - goal_create Tool实现
  - 优先级：P0 | 预估：6h

- [ ] 实现目标AI拆解推理Node（`backend/agents/goal/nodes/goal_decompose.py`）
  - LLM推理拆解方案（参考RAG+KG历史案例）
  - 集团目标→公司→部门→AI级拆解
  - goal_decompose Tool实现
  - 优先级：P0 | 预估：8h

- [ ] 实现目标对齐校验Node（`backend/agents/goal/nodes/goal_align.py`）
  - 上下级目标方向与数值一致性校验
  - 偏差自动标记与调整建议生成
  - goal_align_check Tool实现
  - 优先级：P0 | 预估：6h

- [ ] 实现目标进度跟踪Node（`backend/agents/goal/nodes/goal_track.py`）
  - 进度自动计算
  - 多层级钻取可视化数据生成
  - 优先级：P0 | 预估：6h

- [ ] 实现目标调整Node（`backend/agents/goal/nodes/goal_adjust.py`）
  - 人类下达调整指令→AI执行→级联更新下级目标→通知受影响方
  - 优先级：P1 | 预估：4h

- [ ] 组装目标管理SubGraph，定义条件边
  - 拆解是否对齐？→是→确认 / 否→AI生成调整建议
  - 优先级：P0 | 预估：4h

### 16. 流程推理SubGraph

- [ ] 定义ProcessState数据结构（`backend/agents/process/state.py`）
  - 流程本身是LangGraph图，包含节点/边/执行上下文/目标关联
  - 与设计文档1.2 ProcessState对齐
  - 优先级：P0 | 预估：4h

- [ ] 实现流程设计推理Node（`backend/agents/process/nodes/process_design.py`）
  - AI按人类指令自主设计流程（节点配置/触发条件/流转规则/AI驱动配置）
  - 流程目标关联（每个流程必须关联至少一个目标）
  - process_design Tool实现
  - 优先级：P0 | 预估：10h

- [ ] 实现流程节点执行Node（`backend/agents/process/nodes/process_execute.py`）
  - AI自主驱动流程节点执行
  - 关键节点预留人类决策入口（对话框审批）
  - process_execute Tool实现
  - 优先级：P0 | 预估：8h

- [ ] 实现流程流转条件推理Node（`backend/agents/process/nodes/process_route.py`）
  - AI推理决定流转方向（串行/并行/分支/合并）
  - 驳回/跳转规则处理
  - 优先级：P0 | 预估：6h

- [ ] 实现流程异常处理推理Node（`backend/agents/process/nodes/process_exception.py`）
  - 超时/失败检测→AI自动重试→暂停流程→通知负责人
  - 死循环检测→AI自动终止
  - 优先级：P1 | 预估：6h

- [ ] 实现流程追溯记录Node（`backend/agents/process/nodes/process_trace.py`）
  - 每步执行记录（执行者/时间/结果）
  - 支持查询/导出日志
  - 优先级：P0 | 预估：4h

- [ ] 组装流程推理SubGraph，定义条件边
  - 流程本身也是LangGraph图，AI推理流转
  - 优先级：P0 | 预估：6h

### 17. 工单管理SubGraph

- [ ] 实现工单自动创建服务（`backend/agents/ticket/ticket_service.py`）
  - 人类指令/AI决策/系统操作自动触发工单创建
  - 工单要素完整性校验
  - LangGraph执行轨迹关联
  - 优先级：P0 | 预估：6h

- [ ] 实现工单生命周期管理（`backend/agents/ticket/lifecycle.py`）
  - 创建→执行中→待验证→已完成→归档完整流转
  - 状态流转规则校验（禁止跳过状态）
  - 优先级：P0 | 预估：6h

- [ ] 实现工单成果验证（`backend/agents/ticket/verification.py`）
  - AI或人类对成果进行验证
  - 验证通过→已完成，不通过→退回执行中
  - 优先级：P0 | 预估：4h

- [ ] 实现工单多维查询与归档（`backend/agents/ticket/query.py`）
  - 按时间/来源/类型/执行主体/状态/关联目标多维查询
  - 归档后只读可查询
  - 优先级：P0 | 预估：6h

### 18. 成本决策SubGraph

- [ ] 定义成本相关数据结构与BudgetService（`backend/agents/cost/`）
  - 预算层级/类型/分配/限制
  - LLM调用成本追踪
  - 与设计文档4.2.5 Budget / LLMCostTracking对齐
  - 优先级：P0 | 预估：4h

- [ ] 实现预算配置与分配Node（`backend/agents/cost/nodes/budget_config.py`）
  - AI按人类指令自主配置四级预算
  - 预算分配（上级→下级，总额不超限）
  - 预算限制策略（预警阈值/超限阻断）
  - budget_check Tool实现
  - 优先级：P0 | 预估：8h

- [ ] 实现成本实时监控Node（`backend/agents/cost/nodes/cost_monitor.py`）
  - AI任务/API调用/资源使用成本实时记录
  - 预算使用率/剩余预算/消耗趋势
  - 预算达到阈值→自动预警
  - 预算超限→阻断新任务
  - cost_record Tool实现
  - 优先级：P0 | 预估：8h

- [ ] 实现成本报表与分析Node（`backend/agents/cost/nodes/cost_report.py`）
  - AI自主生成日/周/月/季/年成本报表
  - ClickHouse分析查询
  - 高成本环节识别+优化建议
  - 优先级：P1 | 预估：8h

- [ ] 组装成本决策SubGraph，定义条件边
  - 预算是否超限？→否→正常执行 / 是→预警或阻断
  - 优先级：P0 | 预估：4h

### 19. 多公司管理SubGraph

- [ ] 实现公司创建与管理服务（`backend/agents/company/company_service.py`）
  - AI按人类指令自主创建公司+初始化独立数据空间
  - 公司状态管理（启用/停用/注销）
  - 公司注销时活跃工单检查
  - 优先级：P0 | 预估：8h

- [ ] 实现数据隔离服务（`backend/agents/company/data_isolation.py`）
  - PostgreSQL RLS行级安全
  - Milvus分区键隔离
  - Neo4j图分区隔离
  - 集团层汇总数据查询
  - 优先级：P0 | 预估：8h

- [ ] 实现跨公司协作管理（`backend/agents/company/cross_company.py`）
  - 跨公司任务创建与配置
  - 数据共享授权与管控
  - 优先级：P1 | 预估：8h

- [ ] 实现统一管控服务（`backend/agents/company/unified_control.py`）
  - 集团策略同步至所有公司
  - 优先级：P1 | 预估：4h

- [ ] 组装多公司管理SubGraph
  - 优先级：P0 | 预估：4h

### 20. 组织架构SubGraph

- [ ] 实现组织架构管理服务（`backend/agents/org/org_service.py`）
  - 集团→公司→部门→用户四级层级维护
  - 层级约束校验（禁止循环层级）
  - 架构模板管理
  - 优先级：P0 | 预估：8h

- [ ] 实现岗位与人员管理（`backend/agents/org/position_service.py`）
  - 岗位配置（名称/职责/权限范围）
  - 人类员工与AI数字员工隶属分配
  - 人员自动继承部门权限与策略
  - 优先级：P0 | 预估：6h

- [ ] 实现架构同步级联更新（`backend/agents/org/org_sync.py`）
  - 部门合并/拆分/撤销→自动同步权限/目标/流程/AI分配
  - 孤立节点检测与通知
  - 优先级：P0 | 预估：8h

- [ ] 实现组织架构可视化数据生成（`backend/agents/org/org_visual.py`）
  - 架构图数据（供前端渲染）
  - 优先级：P1 | 预估：4h

- [ ] 组装组织架构SubGraph
  - 优先级：P0 | 预估：4h

### 21. AI数字员工管理SubGraph（核心CRUD）

- [ ] 实现AI数字员工创建与配置服务（`backend/agents/agent_mgmt/agent_service.py`）
  - AI按人类指令自主创建Agent
  - 基础信息/能力/权限配置
  - 能力标签库管理
  - 状态管理（启用/停用/注销）
  - 优先级：P0 | 预估：8h

- [ ] 实现AI数字员工权限推理与分配（`backend/agents/agent_mgmt/permission.py`）
  - 按所属层级自动分配权限
  - 越级操作检测与拒绝
  - 优先级：P0 | 预估：6h

- [ ] 实现AI数字员工进化记录管理（`backend/agents/agent_mgmt/evolution.py`）
  - 技能版本轨迹完整记录
  - 按时间线查询
  - 优先级：P1 | 预估：4h

### 22. M2验收标准

- [ ] 双路知识引擎可用：RAG+KG双路召回+重排序，检索精度优于单路RAG
- [ ] 目标管理完整可用：创建→拆解→对齐校验→进度跟踪→调整，拆解由LLM推理
- [ ] 流程推理完整可用：设计→执行→监控→异常处理→追溯，流程本身是LangGraph图
- [ ] 工单全生命周期管理：自动创建→执行→验证→归档，多维查询
- [ ] 成本控制完整可用：预算配置→实时监控→预警→报表，超限自动阻断
- [ ] 多公司数据隔离有效，跨公司协作需授权
- [ ] 组织架构变更级联更新正确
- [ ] AI数字员工CRUD与权限控制正确
- [ ] 外部知识采集与管理闭环可用
- [ ] 知识库分级权限正确（集团级全可见，个人级仅本人可见）

---

## M3: Phase 3 — 高级特性

> **里程碑目标**：多Agent复杂协作+事件感知+治理监督+系统管理AI流程化，系统具备自主感知推理能力
> **依赖**：M2完成
> **预估工期**：6-8周

### 23. 多Agent协作调度SubGraph

- [ ] 定义CollaborationState数据结构（`backend/agents/collaboration/state.py`）
  - 任务/子任务/Agent分配方案/协作关系图
  - 与设计文档1.2 CollaborationState对齐
  - 优先级：P0 | 预估：3h

- [ ] 实现任务AI拆分推理Node（`backend/agents/collaboration/nodes/task_decompose.py`）
  - LLM推理复杂任务拆分方案
  - 依赖关系图（DAG）构建
  - task_decompose Tool实现
  - 优先级：P0 | 预估：8h

- [ ] 实现Agent能力匹配推理Node（`backend/agents/collaboration/nodes/agent_match.py`）
  - AI推理能力匹配+负载均衡
  - agent_assign Tool实现
  - 优先级：P0 | 预估：8h

- [ ] 实现负载评估与动态调度Node（`backend/agents/collaboration/nodes/load_balance.py`）
  - 实时Agent负载监控
  - 过载自动迁移任务
  - 闲置Agent识别
  - 优先级：P0 | 预估：6h

- [ ] 实现多Agent协作沟通Node（`backend/agents/collaboration/nodes/collab_comm.py`）
  - Agent间实时会话（一对一/群组）
  - 信息同步与反馈
  - 沟通记录归档至工单
  - 优先级：P1 | 预估：8h

- [ ] 实现DAG编排执行引擎（`backend/agents/collaboration/dag_executor.py`）
  - 多Agent并行/串行执行
  - 依赖关系解析与调度
  - 部分失败处理
  - 优先级：P0 | 预估：10h

- [ ] 组装协作调度SubGraph，定义条件边
  - 是否需要跨Agent协作？→是→多Agent会话 / 否→单Agent执行
  - 优先级：P0 | 预估：4h

### 24. 事件感知层

- [ ] 实现Kafka事件总线管理（`backend/event_bus/`）
  - 事件Topic管理（heartbeat/task_status/budget_alert/anomaly/knowledge_change/org_change/approval）
  - 事件发布与订阅
  - 事件分区与消费者组
  - 优先级：P0 | 预估：8h

- [ ] 实现AI感知-推理-行动循环触发器（`backend/event_bus/ai_perception.py`）
  - 事件→AI感知→进入Agent的推理循环
  - 不是传统handler，而是AI自主推理决策
  - 优先级：P0 | 预估：8h

- [ ] 实现心跳事件流处理（`backend/event_bus/heartbeat_processor.py`）
  - Agent心跳事件消费
  - 心跳异常检测（超时阈值）
  - 异常→触发Agent异常处理推理
  - 全部Agent异常→最高级别告警
  - 优先级：P0 | 预估：6h

- [ ] 实现预算预警事件处理（`backend/event_bus/budget_processor.py`）
  - 预算达到阈值→触发AI成本决策推理
  - 优先级：P1 | 预估：4h

- [ ] 实现组织变更事件级联处理（`backend/event_bus/org_change_processor.py`）
  - 组织变更→触发级联更新推理
  - 优先级：P1 | 预估：4h

### 25. 治理监督SubGraph

- [ ] 定义GovernanceState数据结构（`backend/agents/governance/state.py`）
  - 监控范围/仪表盘数据/异常列表/待审批事项
  - 与设计文档1.2 GovernanceState对齐
  - 优先级：P0 | 预估：3h

- [ ] 实现全局指标聚合Node（`backend/agents/governance/nodes/metrics_aggregate.py`）
  - AI运行状态/目标达成率/成本使用率/异常预警/工单效率
  - ClickHouse实时聚合查询
  - 多维度汇总（按公司/部门/时间）
  - 优先级：P0 | 预估：8h

- [ ] 实现异常检测推理Node（`backend/agents/governance/nodes/anomaly_detect.py`）
  - AI推理异常检测（非规则阈值）
  - 异常严重度评估
  - 实时预警推送
  - 优先级：P0 | 预估：8h

- [ ] 实现审批流程推理Node（`backend/agents/governance/nodes/approval_process.py`）
  - AI推理审批路由（单人/会签/逐级）
  - approval_submit Tool实现
  - 审批结果记录与关联工单
  - 优先级：P0 | 预估：8h

- [ ] 实现决策记录Node（`backend/agents/governance/nodes/decision_record.py`）
  - 治理层决策完整记录
  - 决策内容/时间/决策人/关联工单
  - 优先级：P0 | 预估：4h

- [ ] 实现全局监控仪表盘前端（`frontend/views/dashboard/`）
  - 核心指标展示
  - 异常预警钻取
  - 多维度汇总切换
  - 优先级：P1 | 预估：12h

- [ ] 组装治理监督SubGraph，定义条件边
  - 异常严重度？→低→AI自主处理 / 高→通知治理层
  - 优先级：P0 | 预估：4h

### 26. 系统管理AI流程SubGraph

- [ ] 定义SysMgmtState数据结构（`backend/agents/sys_mgmt/state.py`）
  - 操作类型/目标组件/操作计划/执行结果/工单/反思
  - 与设计文档1.2 SysMgmtState对齐
  - 优先级：P0 | 预估：3h

- [ ] 实现管理需求理解Node（`backend/agents/sys_mgmt/nodes/mgmt_understand.py`）
  - AI理解系统管理需求
  - 影响范围评估推理
  - 风险等级评估
  - 优先级：P0 | 预估：6h

- [ ] 实现操作规划与审批推理Node（`backend/agents/sys_mgmt/nodes/mgmt_plan.py`）
  - AI推理管理操作计划
  - 操作风险等级→低→AI自主执行 / 中→通知管理层 / 高→需治理层审批
  - 优先级：P0 | 预估：8h

- [ ] 实现管理操作执行Node（`backend/agents/sys_mgmt/nodes/mgmt_execute.py`）
  - sys_config_change / sys_backup / sys_restore / sys_scale / sys_upgrade / sys_inspect Tool实现
  - 执行过程记录与工单关联
  - 优先级：P0 | 预估：10h

- [ ] 实现管理操作验证与反思Node（`backend/agents/sys_mgmt/nodes/mgmt_verify.py`）
  - 执行结果验证
  - AI反思报告生成
  - 失败回滚
  - 优先级：P0 | 预估：6h

- [ ] 组装系统管理AI流程SubGraph
  - 优先级：P0 | 预估：4h

### 27. 安全审计模块

- [ ] 实现AI权限推理服务（`backend/security/permission_reasoning.py`）
  - AI推理权限决策（非RBAC硬编码）
  - 分级权限控制与最小权限原则
  - 优先级：P0 | 预估：8h

- [ ] 实现操作审计日志服务（`backend/security/audit_log.py`）
  - 所有AI操作与人类指令完整记录
  - Elasticsearch日志索引与查询
  - 多维度审计日志查询
  - 优先级：P0 | 预估：6h

- [ ] 实现安全防护服务（`backend/security/protection.py`）
  - HTTPS加密传输
  - SQL注入/XSS/DDoS防护
  - 敏感数据脱敏
  - 2FA双因素认证（治理层/管理层）
  - 优先级：P0 | 预估：8h

### 28. M3验收标准

- [ ] 多Agent协作：复杂任务可自动拆分→智能分配→DAG编排执行→结果融合
- [ ] 事件感知：系统事件→AI感知→推理→行动循环正确触发
- [ ] 心跳异常：Agent心跳超时→自动检测→备用Agent接管→通知人类
- [ ] 治理监督：仪表盘核心指标正确展示，异常实时预警，审批流程推理正确
- [ ] 系统管理AI流程：配置变更/备份/恢复/扩容等操作有工单/追溯/反思
- [ ] 安全审计：所有操作有审计日志，权限推理正确，安全防护有效
- [ ] 协作AI不可用时任务自动迁移至备用AI

---

## M4: Phase 4 — 优化完善

> **里程碑目标**：自主进化+蒸馏学习+成本优化+性能调优，系统可持续自主进化运行
> **依赖**：M3完成
> **预估工期**：4-6周

### 29. 蒸馏学习与Skill提炼

- [ ] 实现人类员工知识蒸馏服务（`backend/agents/distillation/distillation_service.py`）
  - 自动采集人类工作输出/文档/日志
  - AI挖掘隐性知识→提炼为显性知识
  - 结构化为标准知识资产（标题/内容/标签/来源）
  - 入库公共知识库对应层级
  - distill_knowledge Tool实现
  - 优先级：P0 | 预估：10h

- [ ] 实现蒸馏知识→AI Skill转化（`backend/agents/distillation/skill_transform.py`）
  - 蒸馏知识转化为LangGraph @tool形式的AI Skill
  - Skill自动对接至匹配的业务流程节点
  - Skill版本管理
  - 优先级：P0 | 预估：8h

- [ ] 实现蒸馏效果统计分析（`backend/agents/distillation/distillation_stats.py`）
  - 定期生成蒸馏效果报表（采集量/提炼率/应用率/淘汰率）
  - 新人上手速度/AI Skill应用次数
  - 优先级：P1 | 预估：6h

- [ ] 实现知识管理闭环（`backend/agents/distillation/knowledge_lifecycle.py`）
  - 知识资产持续迭代/更新/淘汰
  - 超过周期未引用→标记待淘汰→通知确认
  - 优先级：P1 | 预估：6h

### 30. Agent自主学习与互训

- [ ] 实现Agent自主学习服务（`backend/agents/learning/self_learning.py`）
  - 从公共知识库/历史工单/任务成果中自主学习
  - 学习完成后自动更新能力标签
  - 优先级：P0 | 预估：8h

- [ ] 实现任务反思服务（`backend/agents/learning/reflection.py`）
  - 每个任务完成后自动生成反思报告
  - 成功→总结经验→形成最佳实践Skill
  - 失败→分析原因→改进Skill
  - 反思报告关联至对应工单
  - 优先级：P0 | 预估：8h

- [ ] 实现人类培训服务（`backend/agents/learning/human_training.py`）
  - 人类上传培训资料/下达培训目标→AI自主执行培训学习
  - 学习完成后反馈学习成果
  - 培训资料格式校验（PDF/DOCX/TXT/MD）
  - 优先级：P1 | 预估：6h

- [ ] 实现AI互训服务（`backend/agents/learning/ai_cross_training.py`）
  - 检测AI间能力差距→高能力AI自主发起培训
  - 低能力AI完成学习后能力标签更新
  - 互训结果反馈至人类对话框
  - 优先级：P2 | 预估：8h

- [ ] 实现进化记录完整管理（`backend/agents/learning/evolution_record.py`）
  - 技能迭代轨迹完整记录（时间/变更内容/来源）
  - 按时间线查询
  - 优先级：P1 | 预估：4h

### 31. 知识图谱自动扩展与系统知识自主演进

- [ ] 实现知识图谱自动扩展（`backend/knowledge/graph_auto_expand.py`）
  - 新知识入库时自动识别实体/关系→扩展图谱
  - 图谱一致性维护
  - 优先级：P1 | 预估：8h

- [ ] 实现系统知识自主演进（`backend/knowledge/system_knowledge_evolution.py`）
  - AI发现规则过时→自动生成变更建议
  - 变更建议→系统管理AI流程执行变更
  - 变更依赖分析（depends_on/depended_by级联影响）
  - 优先级：P1 | 预估：8h

### 32. 成本自主优化推理

- [ ] 实现成本自主优化推理Node（`backend/agents/cost/nodes/cost_optimize.py`）
  - AI识别高成本环节→生成优化建议
  - LLM调用参数自主调优（温度/token限制/模型选择）
  - Agent任务调度成本优化
  - 优先级：P1 | 预估：8h

- [ ] 实现AI自主系统参数优化（`backend/agents/sys_mgmt/nodes/auto_optimize.py`）
  - 系统巡检→诊断→建议→执行
  - 参数自动调优（缓存策略/连接池/超时设置等）
  - 优先级：P2 | 预估：6h

### 33. 性能调优与压测

- [ ] 实现对话框指令响应性能优化
  - 响应时间≤1秒优化（LLM流式响应/预加载/缓存）
  - 优先级：P0 | 预估：8h

- [ ] 实现并发性能优化
  - 10000人类用户并发支持
  - 200000 AI数字员工并发运行支持
  - 1000条流程并行执行支持
  - K8s HPA弹性伸缩策略调优
  - 优先级：P0 | 预估：10h

- [ ] 实现数据处理性能优化
  - 日均100000条数据处理
  - 报表生成时间≤10秒（ClickHouse优化）
  - 单工单附件≥100MB支持
  - 优先级：P1 | 预估：8h

- [ ] 实现可靠性保障优化
  - 系统可用性≥99.9%
  - 故障自动切换≤30秒
  - 每日全量备份+每小时增量备份
  - 数据恢复时间≤1小时
  - 优先级：P1 | 预估：8h

- [ ] 执行全系统压力测试与性能基准测试
  - 对话并发压测
  - Agent并发运行压测
  - 知识检索延迟测试
  - 流程并行执行压测
  - 优先级：P0 | 预估：8h

### 34. 兼容性与多语言

- [ ] 实现浏览器兼容适配（Chrome/Edge/Firefox/Safari最新3版本）
  - 优先级：P1 | 预估：4h

- [ ] 实现移动端兼容适配（Android 9.0+/iOS 14+）
  - 微信对话框移动端优化
  - 优先级：P1 | 预估：6h

- [ ] 完善中英文双语i18n支持
  - 对话框双语切换
  - AI反馈双语支持
  - 优先级：P2 | 预估：4h

### 35. 可观测性与运维

- [ ] 实现OpenTelemetry+Jaeger链路追踪集成
  - 跨Agent调用链追踪
  - LangGraph执行链路可视化
  - 优先级：P1 | 预估：6h

- [ ] 实现Prometheus+Grafana监控告警集成
  - 系统指标采集
  - Agent运行监控面板
  - 自定义告警规则
  - 优先级：P1 | 预估：6h

- [ ] 实现K8s生产部署Helm Charts完善
  - 数据库跨区域主从复制配置
  - 故障自动切换配置
  - 优先级：P1 | 预估：6h

### 36. M4验收标准

- [ ] 蒸馏学习：人类工作成果可自动采集→提炼→结构化→入库→转化为AI Skill→对接业务流程
- [ ] Agent自主学习：完成任务后自动反思→提取经验→更新能力
- [ ] AI互训：高能力AI可向低能力AI发起培训，能力差距可消除
- [ ] 知识图谱可自动扩展，新知识入库后图谱结构同步更新
- [ ] 系统知识可自主演进，AI可发现规则过时并生成变更建议
- [ ] 成本自主优化：AI可识别高成本环节并生成优化建议
- [ ] 性能达标：对话框响应≤1秒，10000并发，200000 Agent并发，报表≤10秒
- [ ] 可靠性达标：可用性≥99.9%，故障切换≤30秒
- [ ] 链路追踪与监控告警可用

---

## M5: Phase 5 — 第三方Agent生态扩展

> **里程碑目标**：第三方Agent适配层可用，可接入OpenClaw/Hermes等多种外部Agent框架
> **依赖**：M1（Agent运行时）完成
> **预估工期**：4-6周

### 39. Agent Adapter核心层

- [ ] 实现AgentAdapter抽象基类（`backend/agent_runtime/adapter/base.py`）
  - 定义AgentAdapter ABC：execute / get_capabilities / health_check / initialize / shutdown
  - Capability / AgentResult / HealthStatus 数据类
  - 优先级：P0 | 预估：4h

- [ ] 实现AdapterRegistry注册中心（`backend/agent_runtime/adapter/registry.py`）
  - register / unregister / get / list_all / list_enabled
  - list_by_capability / list_by_type 按能力和类型筛选
  - 优先级：P0 | 预估：3h

- [ ] 实现AdapterPod包装器（`backend/agent_runtime/adapter/adapter_pod.py`）
  - 包装AgentAdapter为Pod，兼容PodRegistry统一管理
  - execute_cycle / run_async / enable / disable / unregister
  - register_adapter_pod便捷注册函数
  - 优先级：P0 | 预估：4h

### 40. 协议适配器实现

- [ ] 实现MCP协议适配器（`backend/agent_runtime/adapter/mcp_adapter.py`）
  - MCPClient连接MCP Server
  - 自动发现工具能力
  - 通用MCP协议对接（兼容OpenClaw、Hermes等任何MCP兼容Agent）
  - 优先级：P0 | 预估：8h

- [ ] 实现ACP协议基础客户端（`backend/agent_runtime/adapter/acp_adapter.py`）
  - stdio JSON-RPC通信
  - initialize / prompt session管理
  - ACPAdapter通用适配器
  - 优先级：P1 | 预估：8h

- [ ] 实现HTTP（OpenAI兼容）适配器（`backend/agent_runtime/adapter/http_adapter.py`）
  - httpx AsyncClient集成
  - Chat Completions API格式
  - 健康检查（/v1/models）
  - 优先级：P1 | 预估：6h

### 41. 特定Agent框架适配器

- [ ] 实现OpenClaw适配器（`backend/agent_runtime/adapter/openclaw_adapter.py`）
  - 基于ACP协议包装OpenClaw Agent
  - 默认能力标签：代码执行、文件操作、网络访问、浏览器自动化
  - 优先级：P1 | 预估：6h

- [ ] 实现Hermes适配器（`backend/agent_runtime/adapter/hermes_adapter.py`）
  - HermesAdapter（ACP子进程）和HermesHTTPAdapter（HTTP API）两种模式
  - 默认能力标签：深度推理、代码执行、搜索、记忆
  - 优先级：P2 | 预估：6h

### 42. 现有模块适配

- [ ] 扩展AgentService支持adapter_type（`backend/agents/agent_mgmt/agent_service.py`）
  - create_agent增加adapter_type和adapter_config参数
  - 增加AGENT_ADAPTER_TYPES常量
  - 优先级：P0 | 预估：2h

- [ ] 主编排图Agent派发支持AdapterPod
  - Agent派发Node根据能力标签同时查询PodRegistry和AdapterRegistry
  - 自适应路由至原生Pod或AdapterPod
  - 优先级：P1 | 预估：4h

### 43. M5验收标准

- [ ] AgentAdapter抽象基类可用，自定义适配器可实现标准接口
- [ ] 核心协议适配器（MCP/ACP/HTTP）均可正常工作
- [ ] OpenClaw适配器可注册为Aeternova数字员工并执行任务
- [ ] Hermes适配器可注册为Aeternova数字员工并执行任务
- [ ] 第三方Agent与原生Agent统一调度管理
- [ ] 第三方Agent状态管理（启用/停用/注销）正常
- [ ] 第三方Agent心跳监测正常
- [ ] 能力自动发现并注册至Aeternova能力标签体系

---

## 跨里程碑任务

### 37. 端到端集成测试

- [ ] M0端到端测试：始祖员工冷启动完整流程验证
  - 优先级：P0 | 预估：4h

- [ ] M1端到端测试：对话框→主编排图→基本指令执行→结果反馈完整链路
  - 优先级：P0 | 预估：8h

- [ ] M2端到端测试：目标拆解→流程执行→工单追踪→成本控制完整业务链路
  - 优先级：P0 | 预估：12h

- [ ] M3端到端测试：多Agent协作→事件感知→异常处理→治理审批完整链路
  - 优先级：P0 | 预估：8h

- [ ] M4端到端测试：蒸馏学习→自主进化→成本优化完整闭环验证
  - 优先级：P0 | 预估：8h

### 38. 安全审计与渗透测试

- [ ] 安全审计日志完整性验证
  - 优先级：P0 | 预估：4h

- [ ] 权限越级操作测试
  - 优先级：P0 | 预估：4h

- [ ] 数据隔离有效性验证
  - 优先级：P0 | 预估：4h

- [ ] 渗透测试（SQL注入/XSS/DDoS/权限绕过）
  - 优先级：P1 | 预估：8h

---

## 任务依赖关系图

```
M0(始祖员工冷启动)
  │
  ▼
M1(核心框架)
  ├─ 5(对话接入层) ──→ 6(主编排图) ──→ 7(Agent运行时)
  ├─ 8(RAG单路引擎) ──→ 6
  ├─ 9(AI可懂知识体系) ──→ 8
  ├─ 10(数据模型) ──→ 7, 8, 9
  └─ 11(通用Tool) ──→ 6
  │
  ▼
M2(核心业务)
  ├─ 13(双路知识引擎) ←─ 8(RAG单路)
  ├─ 14(知识库管理) ←─ 13
  ├─ 15(目标管理) ←─ 6, 13
  ├─ 16(流程推理) ←─ 6, 13, 15
  ├─ 17(工单管理) ←─ 6, 11
  ├─ 18(成本决策) ←─ 6, 17
  ├─ 19(多公司管理) ←─ 6, 10
  ├─ 20(组织架构) ←─ 6, 10
  └─ 21(Agent管理) ←─ 6, 7
  │
  ▼
M3(高级特性)
  ├─ 23(多Agent协作) ←─ 7, 21
  ├─ 24(事件感知层) ←─ 7, 17, 18
  ├─ 25(治理监督) ←─ 6, 18, 20
  ├─ 26(系统管理AI流程) ←─ 6, 13, 17
  └─ 27(安全审计) ←─ 6, 20
  │
  ▼
M4(优化完善)
  ├─ 29(蒸馏学习) ←─ 13, 14, 17
  ├─ 30(自主学习互训) ←─ 7, 13, 21
  ├─ 31(知识图谱扩展) ←─ 13
  ├─ 32(成本优化) ←─ 18
  ├─ 33(性能调优) ←─ 全部M1-M3
  ├─ 34(兼容性) ←─ 5
  └─ 35(可观测性) ←─ 全部M1-M3
  │
  ▼
M5(生态扩展)
  ├─ 39(Adapter核心层) ←─ 7(Agent运行时)
  ├─ 40(协议适配器) ←─ 39
  ├─ 41(框架适配器) ←─ 40
  └─ 42(现有模块适配) ←─ 39, 21(Agent管理)
```

---

## 技术实现要点总结

### AI原生架构核心原则

1. **LangGraph编排一切**：所有业务流程由LangGraph StateGraph驱动，节点=AI Agent能力，边=LLM条件路由，State=业务上下文
2. **RAG+知识图谱双路召回**：知识检索用向量语义检索+知识图谱结构化推理的双路召回，不是数据库查询
3. **对话驱动一切**：人类唯一入口=自然语言对话，指令解析=LLM任务，不是规则匹配
4. **事件驱动+AI感知**：系统事件不是触发传统handler，而是进入AI的感知-推理-行动循环
5. **Skill/Tool原生**：所有能力以LangGraph @tool装饰器形式暴露，不暴露传统REST API
6. **始祖数字员工**：系统冷启动唯一入口，本身也是LangGraph子图
7. **AI可懂知识体系**：系统配置/元数据/规则/流程定义全部以AI可理解形式存入知识库
8. **系统管理即AI流程**：管理操作=AI流程+skill+tool，有工单/追溯/反思
9. **LLM路由，非规则路由**：所有条件边决策由LLM推理完成，不是if-else硬编码
10. **Agent适配器，协议中立**：第三方Agent通过MCP/ACP/HTTP等标准化协议接入，AgentAdapter提供统一接口，不绑定特定Agent框架

### 关键技术栈

| 层次 | 技术 |
|------|------|
| LangGraph编排 | LangGraph (Python) + LangChain |
| Agent运行时 | LangGraph Agent Executor + 自研Agent Pod |
| 前端 | Vue 3 + TypeScript + Vite + Element Plus |
| LLM推理 | GPT-4o / Claude-3.5 / 千问-Max |
| Embedding | BGE-M3 / text-embedding-3-large |
| 向量数据库 | Milvus 2.x |
| 知识图谱 | Neo4j 5.x |
| Reranker | BGE-Reranker-v2-M3 / Cohere Rerank |
| 关系数据库 | PostgreSQL (Citus分布式) |
| 文档数据库 | MongoDB |
| 缓存 | Redis Cluster |
| 文件存储 | MinIO (兼容S3) |
| 分析数据库 | ClickHouse |
| 日志检索 | Elasticsearch |
| 事件总线 | Apache Kafka |
| 容器编排 | Kubernetes (K8s) |
| 链路追踪 | OpenTelemetry + Jaeger |
| 监控告警 | Prometheus + Grafana |
| Agent适配协议 | MCP (Model Context Protocol) / ACP (Agent Client Protocol) |
| 外部Agent框架 | OpenClaw, Hermes Agent, 任何MCP/HTTP兼容Agent |

---

*文档生成时间：2026-05-14*
*基于SPEC.md、SRS.md、DESIGN.md三份文档生成*
