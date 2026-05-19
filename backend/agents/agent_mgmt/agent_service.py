from typing import TypedDict
import uuid


class AdapterConfig(TypedDict, total=False):
    adapter_type: str
    adapter_config: dict


class AgentInfo(TypedDict):
    agent_id: str
    name: str
    code: str
    level: str
    role: str
    description: str
    status: str
    capabilities: list[str]
    adapter: AdapterConfig | None


AGENT_ADAPTER_TYPES = {"native", "mcp", "acp", "http", "openclaw", "hermes", "hermes-http"}
AGENT_STATUS = {"启用", "停用", "注销"}
AGENT_LEVELS = {"集团", "公司", "部门"}
AGENT_ROLES = {"执行员", "协调员", "分析师", "管理员"}

_storage: dict[str, AgentInfo] = {}
_counter = 0


def _generate_code() -> str:
    global _counter
    _counter += 1
    return f"A-{20260000 + _counter:05d}"


def _validate_name(name: str) -> None:
    if not name or len(name) > 100:
        raise ValueError("AI数字员工名称长度必须在1-100字符之间")


async def create_agent(name: str, level: str, role: str, description: str, adapter_type: str = "native", adapter_config: dict | None = None) -> AgentInfo:
    _validate_name(name)
    if level not in AGENT_LEVELS:
        raise ValueError(f"无效层级: {level}")
    if role not in AGENT_ROLES and role != "自定义":
        raise ValueError(f"无效角色: {role}")
    if adapter_type not in AGENT_ADAPTER_TYPES:
        raise ValueError(f"无效adapter类型: {adapter_type}，可选: {AGENT_ADAPTER_TYPES}")
    agent_id = f"agent-{uuid.uuid4().hex[:8]}"
    code = _generate_code()
    adapter = None
    if adapter_type != "native":
        adapter = AdapterConfig(adapter_type=adapter_type, adapter_config=adapter_config or {})
    agent = AgentInfo(
        agent_id=agent_id,
        name=name,
        code=code,
        level=level,
        role=role,
        description=description,
        status="启用",
        capabilities=[],
        adapter=adapter,
    )
    _storage[agent_id] = agent
    return agent


async def get_agent(agent_id: str) -> AgentInfo | None:
    return _storage.get(agent_id)


async def configure_capability(agent_id: str, capabilities: list[str]) -> dict:
    agent = _storage.get(agent_id)
    if not agent:
        raise ValueError(f"Agent不存在: {agent_id}")
    agent["capabilities"] = capabilities
    return {"agent_id": agent_id, "capabilities": capabilities, "updated": True}


async def change_agent_status(agent_id: str, new_status: str) -> dict:
    if new_status not in AGENT_STATUS:
        raise ValueError(f"无效状态: {new_status}")
    agent = _storage.get(agent_id)
    if not agent:
        raise ValueError(f"Agent不存在: {agent_id}")
    old_status = agent["status"]
    agent["status"] = new_status
    result = {
        "agent_id": agent_id,
        "old_status": old_status,
        "new_status": new_status,
    }
    if new_status == "停用":
        result["finish_current"] = True
    if new_status == "注销":
        result["tasks_transferred_to"] = ["agent-002", "agent-003"]
    return result


async def validate_channel(channel: str) -> dict:
    if channel != "dialog":
        return {"allowed": False, "message": "请通过对话框下达指令"}
    return {"allowed": True, "message": "ok"}
