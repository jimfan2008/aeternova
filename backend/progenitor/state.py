from typing import TypedDict


class InstallProgress(TypedDict, total=False):
    pg: bool
    milvus: bool
    neo4j: bool
    kafka: bool
    redis: bool
    errors: list[str]


class SystemInitConfig(TypedDict, total=False):
    database: dict
    llm: dict
    knowledge: dict
    auth: dict
    system: dict


class ProgenitorState(TypedDict, total=False):
    phase: str
    install_progress: InstallProgress
    init_config: SystemInitConfig
    created_agents: list[str]
    system_knowledge_status: dict
    bootstrap_errors: list[dict]


VALID_PHASES = ["安装", "初始化", "引导", "创建Agent", "配置知识", "就绪"]
