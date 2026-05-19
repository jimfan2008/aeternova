import inspect
import json
import logging
from typing import Any, Callable

from agent_runtime.base_tool import BaseTool, ToolSchema

logger = logging.getLogger(__name__)


class ToolRegistry:
    _default: "ToolRegistry | None" = None

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}
        self._disabled: set[str] = set()
        self._aliases: dict[str, str] = {}

    @classmethod
    def get_default(cls) -> "ToolRegistry":
        if cls._default is None:
            cls._default = ToolRegistry()
        return cls._default

    def register(self, tool: BaseTool, alias: str | None = None) -> str:
        self._tools[tool.name] = tool
        if alias:
            self._aliases[alias] = tool.name
        logger.info("Tool registered: %s", tool.name)
        return tool.name

    def register_func(self, name: str, func: Callable, description: str = ""):
        schema = ToolSchema(name=name, description=description)
        class _FuncTool(BaseTool):
            schema = schema
            async def execute(self, **kwargs) -> Any:
                if inspect.iscoroutinefunction(func):
                    return await func(**kwargs)
                return func(**kwargs)
        self.register(_FuncTool())

    def unregister(self, name: str):
        self._tools.pop(name, None)
        self._disabled.discard(name)
        self._aliases = {k: v for k, v in self._aliases.items() if v != name}
        logger.info("Tool unregistered: %s", name)

    def enable(self, name: str):
        resolved = self._aliases.get(name, name)
        self._disabled.discard(resolved)

    def disable(self, name: str):
        resolved = self._aliases.get(name, name)
        if resolved in self._tools:
            self._disabled.add(resolved)

    def is_enabled(self, name: str) -> bool:
        resolved = self._aliases.get(name, name)
        return resolved in self._tools and resolved not in self._disabled

    def get_tool(self, name: str) -> BaseTool | None:
        resolved = self._aliases.get(name, name)
        tool = self._tools.get(resolved)
        if tool and resolved in self._disabled:
            return None
        return tool

    def list_tools(self, include_disabled: bool = False) -> list[BaseTool]:
        tools = list(self._tools.values())
        if not include_disabled:
            tools = [t for t in tools if t.name not in self._disabled]
        return tools

    def list_by_category(self) -> dict[str, list[BaseTool]]:
        cats: dict[str, list[BaseTool]] = {"builtin": []}
        for t in self.list_tools():
            cats.setdefault("builtin", []).append(t)
        return cats

    def match_tools(self, query: str, top_k: int = 3) -> list[tuple[BaseTool, float]]:
        query_lower = query.lower()
        scored = []
        for tool in self.list_tools():
            score = 0.0
            if query_lower in tool.name.lower():
                score += 0.5
            if query_lower in tool.schema.description.lower():
                score += 0.3
            for p in tool.schema.parameters:
                if query_lower in p.name.lower() or query_lower in p.description.lower():
                    score += 0.2
                    break
            if score > 0:
                scored.append((tool, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    async def invoke(self, name: str, **kwargs) -> Any:
        tool = self.get_tool(name)
        if tool is None:
            raise ValueError(f"Tool not found or disabled: {name}")
        errors = tool.validate(**kwargs)
        if errors:
            raise ValueError(f"Tool {name} 参数校验失败: {'; '.join(errors)}")
        logger.info("Tool invoke: %s, params=%s", name, kwargs)
        try:
            result = await tool.execute(**kwargs)
            logger.info("Tool success: %s", name)
            return result
        except Exception as e:
            logger.exception("Tool failed: %s", name)
            raise

    def get_openai_tools(self) -> list[dict]:
        return [t.schema.to_openai_tool() for t in self.list_tools()]

    def install_builtin_tools(self):
        from agent_runtime.builtin_tools import BUILTIN_TOOLS
        for name, tool in BUILTIN_TOOLS.items():
            self.register(tool)
