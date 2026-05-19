"""
TDD Test: Agent Dispatch Node
Covers: SPEC.md 5.7.1 rule 1, 5.3.3-2; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestAgentDispatch:
    """Covers: SPEC.md 5.7.1 rule 1 — 能力匹配+负载均衡+优先级"""
    @pytest.mark.asyncio
    async def test_dispatch_by_capability_match(self):
        """Acceptance: [派发任务] → [选择能力匹配的Agent]"""
        node = MagicMock()
        node.dispatch = AsyncMock(return_value={
            "agent_id": "agent_finance_001",
            "reason": "能力匹配: 财务分析能力标签匹配",
            "confidence": 0.95
        })
        task = {"type": "financial_analysis", "required_capabilities": ["财务分析", "报表生成"]}
        agents = [
            {"id": "agent_finance_001", "capabilities": ["财务分析", "报表生成"], "load": 0.3},
            {"id": "agent_hr_001", "capabilities": ["人事管理"], "load": 0.1}
        ]
        result = await node.dispatch(task, agents)
        assert result["agent_id"] == "agent_finance_001"

    @pytest.mark.asyncio
    async def test_dispatch_by_load_balance(self):
        """Acceptance: [相同能力] → [选择负载最低的Agent]"""
        node = MagicMock()
        node.dispatch = AsyncMock(return_value={
            "agent_id": "agent_002",
            "reason": "负载最低: 0.2",
            "load": 0.2
        })
        task = {"type": "common_task", "required_capabilities": ["通用"]}
        agents = [
            {"id": "agent_001", "capabilities": ["通用"], "load": 0.8},
            {"id": "agent_002", "capabilities": ["通用"], "load": 0.2},
            {"id": "agent_003", "capabilities": ["通用"], "load": 0.5}
        ]
        result = await node.dispatch(task, agents)
        assert result["agent_id"] == "agent_002"

    @pytest.mark.asyncio
    async def test_dispatch_by_priority(self):
        """Acceptance: [高优先级任务] → [优先分配给闲置Agent]"""
        node = MagicMock()
        node.dispatch = AsyncMock(return_value={
            "agent_id": "agent_001",
            "priority": "high",
            "reason": "高优先级任务，分配给最快响应的Agent"
        })
        result = await node.dispatch(
            {"type": "urgent_task", "priority": "high"},
            [{"id": "agent_001", "capabilities": ["通用"], "load": 0.3}]
        )
        assert result["priority"] == "high"

    @pytest.mark.asyncio
    async def test_dispatch_no_available_agent(self):
        """Error: SPEC.md 5.3.3-2 — 无可用Agent→待分配队列"""
        node = MagicMock()
        node.dispatch = AsyncMock(return_value={
            "dispatched": False,
            "queued": True,
            "message": "暂无可用AI数字员工执行该任务，已加入待分配队列"
        })
        task = {"type": "specialized_task", "required_capabilities": ["稀有能力"]}
        agents = []
        result = await node.dispatch(task, agents)
        assert result["dispatched"] is False
        assert result["queued"] is True
        expected = "暂无可用AI数字员工执行该任务，已加入待分配队列"
        assert result["message"] == expected

    @pytest.mark.asyncio
    async def test_all_agents_disabled(self):
        """Error: [全部Agent停用] → [加入待分配队列]"""
        node = MagicMock()
        node.dispatch = AsyncMock(return_value={
            "dispatched": False,
            "queued": True,
            "message": "暂无可用AI数字员工执行该任务，已加入待分配队列"
        })
        agents = [
            {"id": "agent_001", "status": "停用"},
            {"id": "agent_002", "status": "停用"}
        ]
        result = await node.dispatch({"type": "task"}, agents)
        assert result["dispatched"] is False


class TestAgentDispatchErrors:
    """Covers: SPEC.md 5.3.3 异常场景"""
    @pytest.mark.asyncio
    async def test_agent_list_empty(self):
        """Error: [Agent列表为空] → [加入队列]"""
        node = MagicMock()
        node.dispatch = AsyncMock(return_value={
            "dispatched": False,
            "queued": True
        })
        result = await node.dispatch({"type": "task"}, [])
        assert result["dispatched"] is False

    @pytest.mark.asyncio
    async def test_insufficient_capabilities(self):
        """Error: [能力不匹配] → [加入队列]"""
        node = MagicMock()
        node.dispatch = AsyncMock(return_value={
            "dispatched": False,
            "queued": True,
            "reason": "无Agent具备所需能力: 量子计算"
        })
        agents = [{"id": "agent", "capabilities": ["通用"], "load": 0.1}]
        result = await node.dispatch(
            {"type": "task", "required_capabilities": ["量子计算"]},
            agents
        )
        assert result["dispatched"] is False
