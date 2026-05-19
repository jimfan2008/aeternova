import json
import time
import logging
from typing import Any

logger = logging.getLogger(__name__)


class ModelInterface:

    PROVIDERS = {}

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self._model = None
        self._provider = self.config.get("provider", "openai")

    async def initialize(self):
        cfg = self.config
        provider = cfg.get("provider", "openai")
        api_key = cfg.get("api_key", "")
        base_url = cfg.get("base_url", "")
        model_name = cfg.get("model", "")

        if not api_key and not base_url:
            from backend.config import settings
            api_key = api_key or settings.llm.api_key
            base_url = base_url or settings.llm.base_url

        if provider == "openai":
            from langchain_openai import ChatOpenAI
            self._model = ChatOpenAI(
                model=model_name or "gpt-4o",
                api_key=api_key,
                base_url=base_url or "https://api.openai.com/v1",
                temperature=float(cfg.get("temperature", 0.3)),
                max_tokens=int(cfg.get("max_tokens", 4096)),
            )

        elif provider in ("deepseek", "qwen"):
            from langchain_openai import ChatOpenAI
            base = base_url or {
                "deepseek": "https://api.deepseek.com/v1",
                "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            }.get(provider, base_url)
            model = model_name or {"deepseek": "deepseek-chat", "qwen": "qwen-plus"}.get(provider, "")
            self._model = ChatOpenAI(
                model=model, api_key=api_key, base_url=base,
                temperature=float(cfg.get("temperature", 0.3)),
                max_tokens=int(cfg.get("max_tokens", 4096)),
            )

        elif provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            self._model = ChatAnthropic(
                model=model_name or "claude-3-5-sonnet-20241022",
                api_key=api_key,
                temperature=float(cfg.get("temperature", 0.3)),
                max_tokens=int(cfg.get("max_tokens", 4096)),
            )

        elif provider == "ollama":
            from langchain_ollama import ChatOllama
            self._model = ChatOllama(
                model=model_name or "qwen2.5",
                base_url=base_url or "http://localhost:11434",
                temperature=float(cfg.get("temperature", 0.3)),
                num_predict=int(cfg.get("max_tokens", 4096)),
            )

        else:
            from langchain_openai import ChatOpenAI
            self._model = ChatOpenAI(
                model=model_name or "gpt-4o",
                api_key=api_key,
                base_url=base_url or "https://api.openai.com/v1",
                temperature=float(cfg.get("temperature", 0.3)),
                max_tokens=int(cfg.get("max_tokens", 4096)),
            )

        if self._model is None:
            raise ValueError(f"不支持的模型提供商: {provider}")

    async def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        if self._model is None:
            await self.initialize()
        kwargs = {"messages": [{"role": m["role"], "content": m["content"]} for m in messages]}
        if tools:
            from langchain_core.messages import AIMessage
            resp = await self._model.ainvoke(kwargs["messages"], tools=tools)
        else:
            resp = await self._model.ainvoke(kwargs["messages"])
        return {"content": resp.content, "tool_calls": getattr(resp, "tool_calls", []), "usage": getattr(resp, "usage_metadata", {})}

    async def decompose_task(self, goal: str) -> list[dict]:
        resp = await self._model.ainvoke([
            {"role": "system", "content": "将用户任务拆解为子任务JSON数组，格式: [{\"step_id\": 1, \"description\": \"...\", \"depends_on\": []}]"},
            {"role": "user", "content": goal},
        ])
        try:
            return json.loads(resp.content)
        except Exception:
            return [{"step_id": 1, "description": goal, "depends_on": []}]

    async def extract_entities(self, text: str) -> list[dict]:
        resp = await self._model.ainvoke([
            {"role": "system", "content": "从用户输入中提取关键实体JSON数组，格式: [{\"name\": \"...\", \"type\": \"...\", \"value\": \"...\"}]"},
            {"role": "user", "content": text},
        ])
        try:
            return json.loads(resp.content)
        except Exception:
            return []

    async def health_check(self) -> dict:
        try:
            resp = await self._model.ainvoke([{"role": "user", "content": "回复OK"}])
            return {"healthy": True, "response": resp.content[:50]}
        except Exception as e:
            return {"healthy": False, "error": str(e)}
