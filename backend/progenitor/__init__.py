"""
始祖数字员工 (Progenitor Agent) 模块
系统冷启动的唯一入口
"""

from .progenitor_agent import (
    ProgenitorHermesAgent,
    ProgenitorState,
    StartupPhase,
    create_progenitor_graph,
    EnvironmentChecker,
    DependencyManager,
    DatabaseInitializer,
    KnowledgeBaseInitializer
)

from .agent_discovery import (
    HermesAgentManager,
    LocalAgentScanner,
    RemoteAgentDiscoverer,
    AgentMetadata,
    AgentConnection,
    AgentRegistry,
    AgentProtocol,
    AgentFramework
)

__all__ = [
    # Agent 核心
    "ProgenitorHermesAgent",
    "ProgenitorState",
    "StartupPhase",
    "create_progenitor_graph",
    
    # 初始化工具
    "EnvironmentChecker",
    "DependencyManager",
    "DatabaseInitializer",
    "KnowledgeBaseInitializer",
    
    # Agent 发现
    "HermesAgentManager",
    "LocalAgentScanner",
    "RemoteAgentDiscoverer",
    "AgentMetadata",
    "AgentConnection",
    "AgentRegistry",
    "AgentProtocol",
    "AgentFramework"
]

__version__ = "1.0.0"
