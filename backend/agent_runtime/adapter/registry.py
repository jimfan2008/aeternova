import logging

from agent_runtime.adapter.base import AgentAdapter, Capability

logger = logging.getLogger(__name__)


class AdapterRegistry:
    def __init__(self):
        self._adapters: dict[str, AgentAdapter] = {}

    def register(self, adapter: AgentAdapter) -> None:
        self._adapters[adapter.agent_id] = adapter
        logger.info("Adapter registered: %s (type=%s)", adapter.agent_id, adapter.agent_type)

    def unregister(self, agent_id: str) -> None:
        adapter = self._adapters.pop(agent_id, None)
        if adapter:
            logger.info("Adapter unregistered: %s", agent_id)

    def get(self, agent_id: str) -> AgentAdapter | None:
        return self._adapters.get(agent_id)

    def list_all(self) -> list[AgentAdapter]:
        return list(self._adapters.values())

    def list_enabled(self) -> list[AgentAdapter]:
        return [a for a in self._adapters.values() if a.status == "启用"]

    def list_by_capability(self, capability: str) -> list[AgentAdapter]:
        return [
            a for a in self._adapters.values()
            if a.status == "启用" and any(c.name == capability for c in a.capabilities)
        ]

    def list_by_type(self, agent_type: str) -> list[AgentAdapter]:
        return [a for a in self._adapters.values() if a.agent_type == agent_type]
