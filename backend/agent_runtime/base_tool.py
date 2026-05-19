from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolParameter:
    name: str
    type: str = "string"
    description: str = ""
    required: bool = True
    default: Any = None


@dataclass
class ToolSchema:
    name: str
    description: str = ""
    parameters: list[ToolParameter] = field(default_factory=list)

    def to_openai_tool(self) -> dict:
        props = {}
        required = []
        for p in self.parameters:
            props[p.name] = {"type": p.type, "description": p.description}
            if p.required:
                required.append(p.name)
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": props,
                    "required": required,
                },
            },
        }


class BaseTool(ABC):
    schema: ToolSchema

    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        ...

    def validate(self, **kwargs) -> list[str]:
        errors = []
        for p in self.schema.parameters:
            if p.required and p.name not in kwargs:
                errors.append(f"缺少必填参数: {p.name}")
        return errors

    @property
    def name(self) -> str:
        return self.schema.name
