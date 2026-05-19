from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus
from agent_runtime.adapter.acp_adapter import ACPAdapter


class OpenClawAdapter(AgentAdapter):
    """Adapter for OpenClaw Agent via ACP protocol.

    OpenClaw supports the Agent Client Protocol (ACP) for external agent
    integration. This adapter spawns an OpenClaw subprocess and communicates
    over stdio JSON-RPC to delegate tasks to OpenClaw's agent runtime.
    """

    def __init__(self, agent_id: str, openclaw_bin: str = "openclaw", profile: str = "default", name: str = ""):
        super().__init__(agent_id, name)
        self.agent_type = "openclaw"
        self._acp = ACPAdapter(
            agent_id=f"{agent_id}-acp",
            command=[openclaw_bin, "acp", f"--profile={profile}"] if profile else [openclaw_bin, "acp"],
            name=f"{name}-acp",
        )
        self.capabilities = [
            Capability(name="代码执行", description="通过OpenClaw执行代码"),
            Capability(name="文件操作", description="通过OpenClaw读写文件"),
            Capability(name="网络访问", description="通过OpenClaw进行网络请求"),
            Capability(name="浏览器自动化", description="通过OpenClaw控制浏览器"),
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
