import json

import httpx

from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus


class HTTPAdapter(AgentAdapter):
    """Adapter for any OpenAI-compatible HTTP agent endpoint.

    Uses the Chat Completions API format (OpenAI-compatible) to talk to
    third-party agents that expose an HTTP API. This is the simplest
    integration path — any agent framework with an HTTP server can be
    adapted with zero client-side dependencies.
    """

    def __init__(self, agent_id: str, base_url: str, api_key: str = "", model: str = "default", name: str = ""):
        super().__init__(agent_id, name)
        self.agent_type = "http"
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self._client = httpx.AsyncClient(timeout=60.0)

    async def _execute_impl(self, prompt: str, context: dict) -> AgentResult:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": json.dumps(context)},
                {"role": "user", "content": prompt},
            ],
        }
        try:
            resp = await self._client.post(f"{self.base_url}/v1/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            choice = data.get("choices", [{}])[0]
            message = choice.get("message", {})
            return AgentResult(
                output=message.get("content", ""),
                tool_calls=message.get("tool_calls", []),
                metadata={"model": data.get("model", ""), "usage": data.get("usage", {})},
            )
        except Exception as e:
            return AgentResult(output="", error=str(e))

    async def health_check(self) -> HealthStatus:
        try:
            resp = await self._client.get(f"{self.base_url}/v1/models", timeout=5.0)
            return HealthStatus(healthy=resp.is_success, message=f"HTTP {resp.status_code}")
        except Exception as e:
            return HealthStatus(healthy=False, message=str(e))

    async def shutdown(self):
        await self._client.aclose()
