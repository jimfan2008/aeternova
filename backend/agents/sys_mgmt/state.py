from typing import TypedDict, Optional


class Action(TypedDict):
    step: str
    tool: str
    params: dict


class Result(TypedDict):
    step: str
    success: bool
    output: str


class Reflection(TypedDict):
    summary: str
    issues: list[str]
    improvements: list[str]


class SysMgmtState(TypedDict):
    operation: str
    target_component: str
    operation_plan: list[Action]
    execution_result: list[Result]
    ticket_id: Optional[str]
    reflection: Optional[Reflection]


OPERATION_TYPES = {"配置变更", "备份", "恢复", "扩容", "升级", "巡检"}
RISK_LEVELS = {"low", "medium", "high"}


def create_initial_sysmgmt_state(operation: str = "", target_component: str = "") -> SysMgmtState:
    return SysMgmtState(
        operation=operation,
        target_component=target_component,
        operation_plan=[],
        execution_result=[],
        ticket_id=None,
        reflection=None,
    )
