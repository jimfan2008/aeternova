"""
TDD Test: Shared Fixtures & Mocks
Covers: SPEC.md 5.1, 5.8, 6.1, 6.3, DESIGN.md Progenitor SubGraph, TASKS.md M0
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import TypedDict


# ── Progenitor State (design-doc alignment) ────────────────────
class InstallProgress(TypedDict, total=False):
    pg: bool
    milvus: bool
    neo4j: bool
    kafka: bool
    redis: bool
    errors: list[str]


class SystemInitConfig(TypedDict, total=False):
    database: dict
    llm: dict
    knowledge: dict
    auth: dict
    system: dict


class ProgenitorState(TypedDict, total=False):
    phase: str
    install_progress: InstallProgress
    init_config: SystemInitConfig
    created_agents: list[str]
    system_knowledge_status: dict
    bootstrap_errors: list[dict]


# ── Fixture Factories ─────────────────────────────────────────

@pytest.fixture
def mock_llm_response():
    """Returns an AsyncMock for LLM ainvoke calls."""
    mock = AsyncMock()
    mock.content = "mock LLM response"
    return mock


@pytest.fixture
def mock_langgraph_state():
    """Returns a default ProgenitorState fixture."""
    return ProgenitorState(
        phase="安装",
        install_progress=InstallProgress(),
        init_config=SystemInitConfig(),
        created_agents=[],
        system_knowledge_status={},
        bootstrap_errors=[],
    )


@pytest.fixture
def mock_agent():
    """Returns a mock AIAgent instance with SPEC 6.1 fields."""
    return {
        "name": "治理Agent",
        "编号": "AGT-00001",
        "所属层级": "集团",
        "角色": "管理员",
        "能力标签": ["系统管理"],
        "状态": "启用",
        "创建时间": "2026-05-15T00:00:00Z",
        "更新时间": "2026-05-15T00:00:00Z",
    }


@pytest.fixture
def mock_goal():
    """Returns a mock Goal instance with SPEC 6.2 fields."""
    return {
        "name": "系统冷启动完成",
        "描述": "完成始祖Agent冷启动全流程",
        "目标值": 100.0,
        "时间期限": {"开始时间": "2026-05-15T00:00:00Z", "截止时间": "2026-06-15T00:00:00Z"},
        "责任主体": "AGT-00001",
        "层级": "集团",
        "类型": "里程碑",
        "进度": 0.0,
        "状态": "执行中",
    }


@pytest.fixture
def mock_ticket():
    """Returns a mock Ticket instance with SPEC 6.3 fields."""
    return {
        "编号": "TKT-00001",
        "来源": "AI决策",
        "类型": "任务",
        "指令内容": "执行环境检测",
        "执行主体": "AGT-00001",
        "创建时间": "2026-05-15T00:00:00Z",
        "状态": "创建",
        "成果": None,
        "关联目标": None,
    }


@pytest.fixture
def mock_knowledge_item():
    """Returns a mock KnowledgeItem with SPEC 6.4 fields."""
    return {
        "标题": "系统冷启动流程",
        "内容": "始祖Agent冷启动的标准操作流程",
        "层级": "集团",
        "分类标签": ["系统", "冷启动"],
        "版本号": "1.0",
        "创建者": "AGT-00001",
        "创建时间": "2026-05-15T00:00:00Z",
        "来源类型": "AI蒸馏",
    }


@pytest.fixture
def mock_budget():
    """Returns a mock Budget with SPEC 6.5 fields."""
    return {
        "层级": "集团",
        "类型": "资源使用成本",
        "总额": 100000.0,
        "已用额度": 0.0,
        "预警阈值": 80.0,
        "超限策略": "预警",
        "所属组织": "集团总部",
        "生效周期": {"开始时间": "2026-01-01T00:00:00Z", "结束时间": "2026-12-31T00:00:00Z"},
    }


@pytest.fixture
def mock_org_node():
    """Returns a mock OrgNode with SPEC 6.7 fields."""
    return {
        "名称": "集团总部",
        "层级": "集团",
        "上级节点": None,
        "岗位列表": [],
        "人员列表": [],
        "状态": "启用",
    }


@pytest.fixture
def mock_company():
    """Returns a mock Company with SPEC 6.6 fields."""
    return {
        "名称": "恒衍科技",
        "编号": "CMP-00001",
        "状态": "启用",
        "创建时间": "2026-05-15T00:00:00Z",
        "数据空间标识": "ds_cmp_00001",
    }


# ── Async Helpers ─────────────────────────────────────────────

@pytest.fixture
def async_mock_run():
    """Context manager that patches an async target with AsyncMock."""

    def _patch(target, **kwargs):
        patcher = patch(target, new_callable=AsyncMock, **kwargs)
        mock = patcher.start()
        yield mock
        patcher.stop()

    return _patch


@pytest.fixture
def mock_llm_ainvoke():
    """Patch LangChain LLM ainvoke to return controlled response."""
    with patch("langchain_core.language_models.chat_models.BaseChatModel.ainvoke") as mock:
        mock_response = AsyncMock()
        mock_response.content = "mock"
        mock.return_value = mock_response
        yield mock


@pytest.fixture
def mock_graph_state():
    """Creates a fake compiled graph with controlled async stream."""

    class FakeGraph:
        def __init__(self):
            self.ainvoke = AsyncMock(return_value={})

        async def astream(self, state):
            yield state

    return FakeGraph()
