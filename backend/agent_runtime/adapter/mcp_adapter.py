from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus


class MCPAdapter(AgentAdapter):
    """Adapter for any MCP-compatible agent server.

    Uses the Model Context Protocol to discover tools and execute prompts
    on a remote MCP server. Compatible with OpenClaw, Hermes, Claude Code,
    and any other framework exposing an MCP endpoint.
    """

    def __init__(self, agent_id: str, server_url: str, name: str = ""):
        super().__init__(agent_id, name)
        self.agent_type = "mcp"
        self.server_url = server_url
        self._client = None

    async def initialize(self):
        try:
            import importlib
            mcp_mod = importlib.import_module("mcp")
            self._client = mcp_mod.Client(self.server_url)
            tools = await self._client.list_tools()
            self.capabilities = [
                Capability(name=t.get("name", ""), description=t.get("description", ""))
                for t in tools
            ]
        except ImportError:
            self.capabilities = [Capability(name="mcp_agent", description="MCP agent (mcp package not installed)")]

    async def _execute_impl(self, prompt: str, context: dict) -> AgentResult:
        if self._client is None:
            return AgentResult(output="", error="MCP client not initialized", tool_calls=[])
        try:
            result = await self._client.call_tool("agent_execute", {"prompt": prompt, "context": context})
            return AgentResult(
                output=result.get("content", ""),
                tool_calls=result.get("tool_calls", []),
                metadata={"server_url": self.server_url},
            )
        except Exception as e:
            return AgentResult(output="", error=str(e))

    async def health_check(self) -> HealthStatus:
        if self._client is None:
            return HealthStatus(healthy=False, message="MCP client not initialized")
        try:
            await self._client.list_tools()
            return HealthStatus(healthy=True)
        except Exception as e:
            return HealthStatus(healthy=False, message=str(e))

    async def shutdown(self):
        self._client = None
