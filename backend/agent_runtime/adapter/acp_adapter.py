import json
import asyncio
from typing import Any

from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus


class ACPClient:
    """Agent Client Protocol (ACP) base client.

    Manages a subprocess connection over stdio JSON-RPC for communicating
    with ACP-compatible agent runtimes (OpenClaw Codex, Claude Code, etc.).
    """

    def __init__(self, command: list[str], env: dict | None = None):
        self.command = command
        self.env = env or {}
        self._process: asyncio.subprocess.Process | None = None
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._session_id: str | None = None

    async def connect(self):
        self._process = await asyncio.create_subprocess_exec(
            *self.command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env={**__import__("os").environ, **self.env},
        )
        self._reader = self._process.stdout
        self._writer = self._process.stdin

    async def initialize(self) -> dict:
        result = await self._rpc_call("initialize", {"protocolVersion": 1, "clientInfo": {"name": "aeternova"}})
        self._session_id = result.get("sessionId")
        return result

    async def prompt(self, text: str, timeout: float = 60.0) -> dict:
        return await self._rpc_call("prompt", {"text": text, "sessionId": self._session_id}, timeout=timeout)

    async def _rpc_call(self, method: str, params: dict, timeout: float = 30.0) -> dict:
        if self._writer is None:
            raise RuntimeError("ACP client not connected")
        request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        data = (json.dumps(request) + "\n").encode()
        self._writer.write(data)
        await self._writer.drain()
        line = await asyncio.wait_for(self._reader.readline(), timeout=timeout)
        response = json.loads(line.decode())
        if "error" in response:
            raise RuntimeError(f"ACP RPC error: {response['error']}")
        return response.get("result", {})

    async def close(self):
        if self._writer:
            self._writer.close()
            await self._writer.wait_closed()
        if self._process and self._process.returncode is None:
            self._process.kill()
            await self._process.wait()


class ACPAdapter(AgentAdapter):
    """Adapter for any ACP-compatible agent runtime.

    Communicates with external agents (OpenClaw, Claude Code, Codex, Gemini CLI)
    via the Agent Client Protocol over stdio JSON-RPC.
    """

    def __init__(self, agent_id: str, command: list[str], env: dict | None = None, name: str = ""):
        super().__init__(agent_id, name)
        self.agent_type = "acp"
        self.client = ACPClient(command, env)
        self.capabilities = [Capability(name="acp_agent", description="ACP-compatible agent runtime")]

    async def initialize(self):
        await self.client.connect()
        info = await self.client.initialize()
        caps = info.get("capabilities", {})
        tool_list = caps.get("tools", [])
        if tool_list:
            self.capabilities = [Capability(name=t["name"], description=t.get("description", "")) for t in tool_list]

    async def _execute_impl(self, prompt: str, context: dict) -> AgentResult:
        try:
            result = await self.client.prompt(prompt)
            return AgentResult(
                output=result.get("content", ""),
                tool_calls=result.get("toolCalls", result.get("tool_calls", [])),
                metadata={"session_id": self.client._session_id},
            )
        except Exception as e:
            return AgentResult(output="", error=str(e))

    async def health_check(self) -> HealthStatus:
        if self.client._process is None or self.client._process.returncode is not None:
            return HealthStatus(healthy=False, message="ACP process not running")
        return HealthStatus(healthy=True)

    async def shutdown(self):
        await self.client.close()
