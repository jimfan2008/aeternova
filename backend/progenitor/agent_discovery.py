"""
Hermes Agent 自动扫描与对接模块
支持本地和远程 Agent 发现、元数据读取、协议适配
"""

from typing import Any, Dict, List, Optional, Callable, Protocol
from dataclasses import dataclass, asdict
from enum import Enum
import json
import asyncio
import logging
from pathlib import Path
import socket
import httpx
import importlib.util

logger = logging.getLogger(__name__)


# ==================== 协议定义 ====================

class AgentProtocol(str, Enum):
    """支持的 Agent 通信协议"""
    MCP = "mcp"              # Model Context Protocol
    ACP = "acp"              # AI Context Protocol
    HTTP = "http"            # HTTP REST API
    GRPC = "grpc"            # gRPC
    WEBSOCKET = "websocket"  # WebSocket


class AgentFramework(str, Enum):
    """支持的 Agent 框架"""
    HERMES = "hermes"        # Hermes Agent
    OPENCLW = "openclaw"     # OpenClaw Agent
    LANGCHAIN = "langchain"  # LangChain Agent
    SWARM = "swarm"          # Swarm Agent
    AUTOGEN = "autogen"      # AutoGen Agent


@dataclass
class AgentMetadata:
    """Agent 元数据"""
    agent_id: str
    name: str
    framework: AgentFramework
    protocol: AgentProtocol
    version: str
    description: str
    capabilities: List[str]        # 能力标签
    endpoints: Dict[str, str]      # 协议端点 {协议名: URL}
    requirements: Dict[str, str]   # 依赖需求
    config_schema: Dict[str, Any]  # 配置 JSON Schema
    created_at: str
    author: str


@dataclass
class AgentConnection:
    """Agent 连接信息"""
    agent_id: str
    metadata: AgentMetadata
    connection_status: str  # "online", "offline", "unreachable"
    last_heartbeat: str
    protocol: AgentProtocol
    client: Optional[Any] = None


# ==================== 本地 Agent 扫描器 ====================

class LocalAgentScanner:
    """本地 Agent 自动扫描器"""
    
    def __init__(self, search_paths: Optional[List[str]] = None):
        """
        初始化本地扫描器
        
        Args:
            search_paths: 搜索路径列表
        """
        self.search_paths = search_paths or [
            "./backend/agents",
            "./backend/progenitor",
            "~/.aeternova/agents"
        ]
    
    async def discover_local_agents(self) -> List[AgentMetadata]:
        """发现本地 Agent"""
        agents = []
        
        for search_path in self.search_paths:
            path = Path(search_path).expanduser()
            if not path.exists():
                continue
            
            # 扫描所有 Python 文件
            for py_file in path.glob("**/agent.py"):
                try:
                    metadata = await self._extract_agent_metadata(py_file)
                    if metadata:
                        agents.append(metadata)
                except Exception as e:
                    logger.warning(f"解析 Agent 元数据失败 {py_file}: {e}")
        
        return agents
    
    async def _extract_agent_metadata(self, file_path: Path) -> Optional[AgentMetadata]:
        """从 Python 文件提取 Agent 元数据"""
        try:
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找 AGENT_METADATA 定义或 __agent_info__ 注解
            if "AGENT_METADATA" in content:
                # 动态加载模块
                spec = importlib.util.spec_from_file_location("agent_module", file_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                if hasattr(module, 'AGENT_METADATA'):
                    metadata_dict = module.AGENT_METADATA
                    return AgentMetadata(**metadata_dict)
        
        except Exception as e:
            logger.error(f"提取元数据失败 {file_path}: {e}")
        
        return None


# ==================== 远程 Agent 发现器 ====================

class RemoteAgentDiscoverer:
    """远程 Agent 自动发现器"""
    
    def __init__(self, registry_urls: Optional[List[str]] = None):
        """
        初始化远程发现器
        
        Args:
            registry_urls: Agent 注册表 URL 列表
        """
        self.registry_urls = registry_urls or [
            "http://localhost:8000/api/v1/agents",
            "http://agent-registry:8000/api/v1/agents"
        ]
    
    async def discover_remote_agents(self) -> List[AgentMetadata]:
        """从远程注册表发现 Agent"""
        agents = []
        
        async with httpx.AsyncClient() as client:
            for registry_url in self.registry_urls:
                try:
                    response = await client.get(
                        f"{registry_url}/discovery",
                        timeout=5.0
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        for agent_info in data.get("agents", []):
                            metadata = AgentMetadata(**agent_info)
                            agents.append(metadata)
                            logger.info(f"发现远程 Agent: {metadata.agent_id}")
                
                except Exception as e:
                    logger.warning(f"从 {registry_url} 发现 Agent 失败: {e}")
        
        return agents
    
    async def probe_agent_address(self, agent_host: str, agent_port: int) -> Optional[AgentMetadata]:
        """探测 Agent 地址并获取元数据"""
        endpoints = [
            f"http://{agent_host}:{agent_port}/api/v1/metadata",
            f"http://{agent_host}:{agent_port}/agent/metadata",
            f"http://{agent_host}:{agent_port}/metadata"
        ]
        
        async with httpx.AsyncClient() as client:
            for endpoint in endpoints:
                try:
                    response = await client.get(endpoint, timeout=2.0)
                    if response.status_code == 200:
                        data = response.json()
                        return AgentMetadata(**data)
                except Exception:
                    continue
        
        return None


# ==================== 协议适配器 ====================

class ProtocolAdapter:
    """协议适配器基类"""
    
    async def connect(self, metadata: AgentMetadata) -> AgentConnection:
        """连接到 Agent"""
        raise NotImplementedError
    
    async def call_tool(self, connection: AgentConnection, tool_name: str, params: Dict[str, Any]) -> Any:
        """调用 Agent 的工具"""
        raise NotImplementedError
    
    async def disconnect(self, connection: AgentConnection):
        """断开连接"""
        raise NotImplementedError


class HTTPAdapter(ProtocolAdapter):
    """HTTP 协议适配器"""
    
    async def connect(self, metadata: AgentMetadata) -> AgentConnection:
        """连接到 HTTP Agent"""
        http_endpoint = metadata.endpoints.get("http")
        if not http_endpoint:
            raise ValueError(f"Agent {metadata.agent_id} 没有 HTTP 端点")
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{http_endpoint}/health", timeout=3.0)
                status = "online" if response.status_code == 200 else "offline"
            except Exception:
                status = "unreachable"
        
        return AgentConnection(
            agent_id=metadata.agent_id,
            metadata=metadata,
            connection_status=status,
            last_heartbeat="",
            protocol=AgentProtocol.HTTP,
            client=httpx.AsyncClient()
        )
    
    async def call_tool(self, connection: AgentConnection, tool_name: str, params: Dict[str, Any]) -> Any:
        """通过 HTTP 调用工具"""
        if not connection.client:
            raise RuntimeError("连接未建立")
        
        endpoint = connection.metadata.endpoints["http"]
        url = f"{endpoint}/tools/{tool_name}/call"
        
        response = await connection.client.post(url, json=params)
        return response.json()
    
    async def disconnect(self, connection: AgentConnection):
        """断开 HTTP 连接"""
        if connection.client:
            await connection.client.aclose()


class MCPAdapter(ProtocolAdapter):
    """MCP 协议适配器"""
    
    async def connect(self, metadata: AgentMetadata) -> AgentConnection:
        """连接到 MCP Agent"""
        mcp_endpoint = metadata.endpoints.get("mcp")
        if not mcp_endpoint:
            raise ValueError(f"Agent {metadata.agent_id} 没有 MCP 端点")
        
        # 简化实现，实际应调用 MCP 协议
        return AgentConnection(
            agent_id=metadata.agent_id,
            metadata=metadata,
            connection_status="online",
            last_heartbeat="",
            protocol=AgentProtocol.MCP
        )
    
    async def call_tool(self, connection: AgentConnection, tool_name: str, params: Dict[str, Any]) -> Any:
        """通过 MCP 调用工具"""
        # 实现 MCP 协议调用
        raise NotImplementedError("MCP 协议实现中")
    
    async def disconnect(self, connection: AgentConnection):
        """断开 MCP 连接"""
        pass


class WebSocketAdapter(ProtocolAdapter):
    """WebSocket 协议适配器"""
    
    async def connect(self, metadata: AgentMetadata) -> AgentConnection:
        """连接到 WebSocket Agent"""
        ws_endpoint = metadata.endpoints.get("websocket")
        if not ws_endpoint:
            raise ValueError(f"Agent {metadata.agent_id} 没有 WebSocket 端点")
        
        # 简化实现
        return AgentConnection(
            agent_id=metadata.agent_id,
            metadata=metadata,
            connection_status="online",
            last_heartbeat="",
            protocol=AgentProtocol.WEBSOCKET
        )
    
    async def call_tool(self, connection: AgentConnection, tool_name: str, params: Dict[str, Any]) -> Any:
        """通过 WebSocket 调用工具"""
        raise NotImplementedError("WebSocket 协议实现中")
    
    async def disconnect(self, connection: AgentConnection):
        """断开 WebSocket 连接"""
        pass


# ==================== Agent 管理器 ====================

class HermesAgentManager:
    """Hermes Agent 管理器"""
    
    def __init__(self):
        self.local_scanner = LocalAgentScanner()
        self.remote_discoverer = RemoteAgentDiscoverer()
        self.adapters: Dict[AgentProtocol, ProtocolAdapter] = {
            AgentProtocol.HTTP: HTTPAdapter(),
            AgentProtocol.MCP: MCPAdapter(),
            AgentProtocol.WEBSOCKET: WebSocketAdapter()
        }
        self.connections: Dict[str, AgentConnection] = {}
    
    async def scan_all_agents(self) -> List[AgentMetadata]:
        """扫描所有 Agent（本地和远程）"""
        logger.info("开始扫描所有 Agent...")
        
        local_agents = await self.local_scanner.discover_local_agents()
        logger.info(f"发现本地 Agent: {len(local_agents)}")
        
        remote_agents = await self.remote_discoverer.discover_remote_agents()
        logger.info(f"发现远程 Agent: {len(remote_agents)}")
        
        return local_agents + remote_agents
    
    async def connect_agent(self, metadata: AgentMetadata) -> AgentConnection:
        """连接到 Agent"""
        adapter = self.adapters.get(metadata.protocol)
        if not adapter:
            raise ValueError(f"不支持的协议: {metadata.protocol}")
        
        connection = await adapter.connect(metadata)
        self.connections[metadata.agent_id] = connection
        
        logger.info(f"已连接到 Agent {metadata.agent_id}: {connection.connection_status}")
        return connection
    
    async def call_agent_tool(self, agent_id: str, tool_name: str, params: Dict[str, Any]) -> Any:
        """调用 Agent 的工具"""
        connection = self.connections.get(agent_id)
        if not connection:
            raise ValueError(f"Agent {agent_id} 未连接")
        
        adapter = self.adapters[connection.protocol]
        return await adapter.call_tool(connection, tool_name, params)
    
    async def disconnect_agent(self, agent_id: str):
        """断开 Agent 连接"""
        connection = self.connections.get(agent_id)
        if connection:
            adapter = self.adapters[connection.protocol]
            await adapter.disconnect(connection)
            del self.connections[agent_id]
            logger.info(f"已断开 Agent {agent_id} 的连接")
    
    async def get_connected_agents(self) -> List[AgentConnection]:
        """获取所有已连接的 Agent"""
        return list(self.connections.values())
    
    async def export_agent_info(self, agent_id: str, format: str = "json") -> str:
        """导出 Agent 信息"""
        connection = self.connections.get(agent_id)
        if not connection:
            raise ValueError(f"Agent {agent_id} 未连接")
        
        metadata_dict = asdict(connection.metadata)
        
        if format == "json":
            return json.dumps(metadata_dict, indent=2, ensure_ascii=False)
        elif format == "yaml":
            import yaml
            return yaml.dump(metadata_dict, allow_unicode=True)
        else:
            raise ValueError(f"不支持的格式: {format}")


# ==================== 协议中立的 Agent 注册表 ====================

class AgentRegistry:
    """Agent 注册表 - 维护所有 Agent 的发现和连接信息"""
    
    def __init__(self):
        self.agents: Dict[str, AgentMetadata] = {}
        self.connections: Dict[str, AgentConnection] = {}
    
    def register_agent(self, metadata: AgentMetadata):
        """注册 Agent 元数据"""
        self.agents[metadata.agent_id] = metadata
        logger.info(f"已注册 Agent: {metadata.agent_id}")
    
    def unregister_agent(self, agent_id: str):
        """注销 Agent"""
        if agent_id in self.agents:
            del self.agents[agent_id]
            logger.info(f"已注销 Agent: {agent_id}")
    
    def get_agent_by_capability(self, capability: str) -> List[AgentMetadata]:
        """按能力搜索 Agent"""
        return [
            agent for agent in self.agents.values()
            if capability in agent.capabilities
        ]
    
    def get_agents_by_framework(self, framework: AgentFramework) -> List[AgentMetadata]:
        """按框架类型搜索 Agent"""
        return [
            agent for agent in self.agents.values()
            if agent.framework == framework
        ]
    
    def list_all_agents(self) -> List[AgentMetadata]:
        """列出所有已注册的 Agent"""
        return list(self.agents.values())


# ==================== 主程序示例 ====================

async def main():
    """示例：自动扫描和连接 Agent"""
    
    logging.basicConfig(level=logging.INFO)
    
    manager = HermesAgentManager()
    registry = AgentRegistry()
    
    print("=" * 60)
    print("Hermes Agent 自动扫描与对接")
    print("=" * 60)
    
    # 1. 扫描所有 Agent
    print("\n[1] 扫描所有 Agent...")
    all_agents = await manager.scan_all_agents()
    
    for agent in all_agents:
        registry.register_agent(agent)
        print(f"  - {agent.name} ({agent.agent_id})")
        print(f"    框架: {agent.framework.value}, 协议: {agent.protocol.value}")
        print(f"    能力: {', '.join(agent.capabilities)}")
    
    # 2. 连接到可用的 Agent
    print(f"\n[2] 连接到 {len(all_agents)} 个 Agent...")
    for agent in all_agents:
        try:
            connection = await manager.connect_agent(agent)
            print(f"  ✓ {agent.agent_id}: {connection.connection_status}")
        except Exception as e:
            print(f"  ✗ {agent.agent_id}: {e}")
    
    # 3. 列出按能力分类的 Agent
    print("\n[3] 按能力分类...")
    all_capabilities = set()
    for agent in all_agents:
        all_capabilities.update(agent.capabilities)
    
    for capability in sorted(all_capabilities):
        agents = registry.get_agent_by_capability(capability)
        print(f"  能力 '{capability}': {len(agents)} 个 Agent")
        for agent in agents:
            print(f"    - {agent.name}")
    
    # 4. 关闭所有连接
    print("\n[4] 关闭连接...")
    for connection in manager.connections.values():
        await manager.disconnect_agent(connection.agent_id)
    
    print("\n完成！")


if __name__ == "__main__":
    asyncio.run(main())
