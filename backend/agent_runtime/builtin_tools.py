import logging
from typing import Any

from agent_runtime.base_tool import BaseTool, ToolSchema, ToolParameter
from agent_runtime.tools import ALL_TOOLS as TOOLSET_TOOLS

logger = logging.getLogger(__name__)


class CalculatorTool(BaseTool):
    schema = ToolSchema(
        name="calculator",
        description="Execute mathematical calculations: arithmetic, power, trigonometry, etc.",
        parameters=[
            ToolParameter(name="expression", type="string", description="Math expression like 2+3*4"),
        ],
    )

    async def execute(self, expression: str = "") -> dict:
        try:
            allowed = set("0123456789+-*/()., sqrtpi e")
            safe = "".join(c for c in expression if c in allowed)
            if not safe:
                return {"success": False, "error": "Invalid characters in expression", "result": None}
            result = eval(safe, {"__builtins__": {}}, {"sqrt": __import__("math").sqrt, "pi": __import__("math").pi, "e": __import__("math").e})
            return {"success": True, "result": result, "expression": expression}
        except Exception as e:
            return {"success": False, "error": str(e), "result": None}


BUILTIN_TOOLS: dict[str, BaseTool] = {
    "calculator": CalculatorTool(),
    **TOOLSET_TOOLS,
}
