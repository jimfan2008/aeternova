from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus
from agent_runtime.adapter.acp_adapter import ACPAdapter
from agent_runtime.adapter.http_adapter import HTTPAdapter


class HermesAdapter(AgentAdapter):
    """Adapter for Hermes Agent.

    Hermes supports both ACP (Agent Client Protocol) and OpenAI-compatible
    HTTP API. This adapter defaults to ACP for subprocess communication,
    which gives full tool access and conversational memory.
    """

    def __init__(self, agent_id: str, hermes_bin: str = "hermes", profile: str = "bot2", name: str = ""):
        super().__init__(agent_id, name)
        self.agent_type = "hermes"
        self._acp = ACPAdapter(
            agent_id=f"{agent_id}-acp",
            command=[hermes_bin, "-p", profile, "acp"] if profile else [hermes_bin, "acp"],
            name=f"{name}-acp",
        )
        self.capabilities = [
            Capability(name="深度推理", description="通过Hermes进行复杂多步推理"),
            Capability(name="代码执行", description="通过Hermes执行代码"),
            Capability(name="搜索", description="通过Hermes搜索网络"),
            Capability(name="记忆", description="通过Hermes长期记忆"),
        ]

    async def initialize(self):
        await self._acp.initialize()
        caps = await self._acp.get_capabilities()
        if caps:
            self.capabilities = caps

    async def _execute_impl(self, prompt: str, context: dict) -> AgentResult:
        return await self._acp._execute_impl(prompt, context)

    async def health_check(self) -> HealthStatus:
        return await self._acp.health_check()

    async def shutdown(self):
        await self._acp.shutdown()


class HermesHTTPAdapter(AgentAdapter):
    """Adapter for Hermes Agent via its OpenAI-compatible HTTP API.

    Hermes can run as an API server exposing an OpenAI-compatible endpoint.
    This adapter uses the simpler HTTP path (no subprocess).
    """

    def __init__(self, agent_id: str, base_url: str = "http://localhost:39000", api_key: str = "", model: str = "", name: str = ""):
        super().__init__(agent_id, name)
        self.agent_type = "hermes-http"
        self._http = HTTPAdapter(f"{agent_id}-http", base_url, api_key, model or "hermes-default", name)
        self.capabilities = [Capability(name="hermes_api", description="Hermes HTTP API")]

    async def initialize(self):
        await self._http.initialize()

    async def _execute_impl(self, prompt: str, context: dict) -> AgentResult:
        return await self._http._execute_impl(prompt, context)

    async def health_check(self) -> HealthStatus:
        return await self._http.health_check()

    async def shutdown(self):
        await self._http.shutdown()
