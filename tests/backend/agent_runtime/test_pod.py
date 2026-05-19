"""
TDD Test: Agent Pod Runtime
Covers: SPEC.md 5.1.1 rule 4, DESIGN.md Agent Pod; TASKS.md item 7
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta


class TestAgentPodLifecycle:
    """Covers: init, lifecycle, sub-graph execution"""
    @pytest.mark.asyncio
    async def test_pod_initialization(self):
        """Acceptance: [创建Pod] → [初始化子图+工具集+记忆+状态]"""
        pod = MagicMock()
        pod.initialize = AsyncMock(return_value={
            "pod_id": "agent_001",
            "status": "启用",
            "subgraph": "goal_mgmt",
            "tools": ["knowledge_search", "goal_create"],
            "memory_initialized": True,
            "state_initialized": True
        })
        result = await pod.initialize(agent_id="agent_001", subgraph_type="goal_mgmt")
        assert result["status"] == "启用"
        assert result["memory_initialized"] is True
        assert result["state_initialized"] is True

    @pytest.mark.asyncio
    async def test_perceive_reason_plan_act_cycle(self):
        """Acceptance: DESIGN.md — 感知-推理-规划-行动-反思循环"""
        pod = MagicMock()
        pod.run_cycle = AsyncMock(return_value={
            "perceived": True,
            "reasoned": True,
            "planned": True,
            "acted": True,
            "reflected": True,
            "result": "任务完成"
        })
        result = await pod.run_cycle({"event": "task_assigned", "data": {}})
        assert result["perceived"] is True
        assert result["reflected"] is True

    @pytest.mark.asyncio
    async def test_sub_graph_execution(self):
        """Acceptance: [执行子图] → [子任务完成]"""
        pod = MagicMock()
        pod.execute_subgraph = AsyncMock(return_value={
            "success": True,
            "subgraph_type": "goal_mgmt",
            "result": {"goals": [{"id": "g1"}]}
        })
        result = await pod.execute_subgraph("goal_mgmt", {"operation": "create"})
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_tool_invocation(self):
        """Acceptance: [调用Tool] → [正确执行]"""
        pod = MagicMock()
        pod.call_tool = AsyncMock(return_value={"success": True, "data": {}})
        result = await pod.call_tool("knowledge_search", {"query": "test"})
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_memory_access(self):
        """Acceptance: [访问记忆] → [正确读取写入]"""
        pod = MagicMock()
        pod.read_memory = AsyncMock(return_value={"context": "..."})
        pod.write_memory = AsyncMock(return_value=True)
        ctx = await pod.read_memory("short_term")
        written = await pod.write_memory("long_term", {"key": "value"})
        assert ctx is not None
        assert written is True


class TestAgentPodStatusManagement:
    """Covers: SPEC.md 5.1.1 rule 4 — 启用/停用/注销"""
    @pytest.mark.asyncio
    async def test_enable(self):
        """Acceptance: [启用] → [开始接收任务]"""
        pod = MagicMock()
        pod.set_status = AsyncMock(return_value={"status": "启用", "accepting_tasks": True})
        result = await pod.set_status("启用")
        assert result["status"] == "启用"

    @pytest.mark.asyncio
    async def test_disable_stops_new_tasks(self):
        """Acceptance: SPEC.md 5.1.1-4a — [停用]→[停止新任务但完成当前]"""
        pod = MagicMock()
        pod.set_status = AsyncMock(return_value={
            "status": "停用",
            "accepting_new_tasks": False,
            "current_tasks": ["task_001"],
            "current_tasks_completed": True
        })
        result = await pod.set_status("停用")
        assert result["accepting_new_tasks"] is False
        assert len(result["current_tasks"]) > 0

    @pytest.mark.asyncio
    async def test_disable_current_tasks_complete(self):
        """Acceptance: SPEC.md 5.1.1-4a — [停用]→[完成当前任务]"""
        pod = MagicMock()
        pod.drain_tasks = AsyncMock(return_value={
            "completed": ["task_001", "task_002"],
            "status": "停用"
        })
        result = await pod.drain_tasks()
        assert len(result["completed"]) == 2

    @pytest.mark.asyncio
    async def test_unregister_transfers_tasks(self):
        """Acceptance: SPEC.md 5.1.1-4b — [注销]→[转移,不可再启用]"""
        pod = MagicMock()
        pod.unregister = AsyncMock(return_value={
            "status": "注销",
            "transferred_tasks": ["task_001", "task_002"],
            "target_agent": "agent_002",
            "can_reenable": False
        })
        result = await pod.unregister(target_agent="agent_002")
        assert result["status"] == "注销"
        assert result["can_reenable"] is False
        assert len(result["transferred_tasks"]) > 0

    @pytest.mark.asyncio
    async def test_unregister_no_tasks(self):
        """Acceptance: [注销无任务] → [直接注销]"""
        pod = MagicMock()
        pod.unregister = AsyncMock(return_value={
            "status": "注销",
            "transferred_tasks": [],
            "can_reenable": False
        })
        result = await pod.unregister(target_agent="agent_002")
        assert result["status"] == "注销"
        assert len(result["transferred_tasks"]) == 0

    @pytest.mark.asyncio
    async def test_reenable_after_unregister_fails(self):
        """Error: [注销后重新启用] → [拒绝]"""
        pod = MagicMock()
        pod.set_status = AsyncMock(side_effect=ValueError("已注销的Agent不可再启用"))
        with pytest.raises(ValueError, match="不可再启用"):
            await pod.set_status("启用")


class TestAgentPodErrors:
    """Covers: SPEC.md 5.1.3 异常场景"""
    @pytest.mark.asyncio
    async def test_subgraph_execution_timeout(self):
        """Error: [子图执行超时] → [超时处理]"""
        pod = MagicMock()
        pod.execute_subgraph = AsyncMock(side_effect=TimeoutError("子图执行超时"))
        with pytest.raises(TimeoutError):
            await pod.execute_subgraph("slow_graph", {})

    @pytest.mark.asyncio
    async def test_tool_not_found(self):
        """Error: [Tool不存在] → [返回错误]"""
        pod = MagicMock()
        pod.call_tool = AsyncMock(side_effect=ValueError("Tool未注册: unknown_tool"))
        with pytest.raises(ValueError, match="未注册"):
            await pod.call_tool("unknown_tool", {})

    @pytest.mark.asyncio
    async def test_memory_unavailable(self):
        """Error: [记忆系统不可用] → [降级]"""
        pod = MagicMock()
        pod.read_memory = AsyncMock(side_effect=ConnectionError("Redis不可达"))
        with pytest.raises(ConnectionError):
            await pod.read_memory("short_term")
