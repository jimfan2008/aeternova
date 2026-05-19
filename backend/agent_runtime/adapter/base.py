from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Capability:
    name: str
    description: str = ""
    parameters: dict = field(default_factory=dict)


@dataclass
class AgentResult:
    output: str
    tool_calls: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    error: str | None = None


@dataclass
class HealthStatus:
    healthy: bool
    message: str = ""
    latency_ms: float = 0.0


class AgentAdapter(ABC):
    agent_id: str
    agent_type: str
    name: str
    capabilities: list[Capability]
    status: str = "启用"

    def __init__(self, agent_id: str, name: str = ""):
        self.agent_id = agent_id
        self.name = name or agent_id
        self.capabilities = []
        self.status = "启用"

    async def execute(self, prompt: str, context: dict | None = None) -> AgentResult:
        return await self._execute_impl(prompt, context or {})

    @abstractmethod
    async def _execute_impl(self, prompt: str, context: dict) -> AgentResult:
        ...

    async def get_capabilities(self) -> list[Capability]:
        return self.capabilities

    async def health_check(self) -> HealthStatus:
        return HealthStatus(healthy=True)

    async def initialize(self):
        pass

    async def shutdown(self):
        pass
