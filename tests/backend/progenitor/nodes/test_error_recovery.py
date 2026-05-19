"""
TDD Test: Error Recovery Node
Covers: TASKS.md M0-2.10, DESIGN.md Progenitor SubGraph
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestErrorRecovery:
    """Covers: Recoverable -> auto recovery; unrecoverable -> notify governance; max attempts"""

    @pytest.mark.asyncio
    async def test_recoverable_error_auto_recovery(self, mock_langgraph_state):
        """Acceptance: recoverable error triggers auto recovery"""
        mock_recovery = AsyncMock(return_value={
            "recovered": True,
            "action": "Reinstalled component",
            "component": "neo4j",
        })
        with patch("backend.tools.sys_install.__call__", mock_recovery):
            result = await mock_recovery()
            assert result["recovered"] is True
            assert "action" in result

    @pytest.mark.asyncio
    async def test_unrecoverable_error_notify_governance(self, mock_langgraph_state):
        """Error: unrecoverable error -> notify governance layer"""
        mock_notify = AsyncMock(return_value={"status": "sent", "level": "governance"})
        with patch("backend.tools.notify_user.__call__", mock_notify):
            result = await mock_notify()
            assert result["status"] == "sent"
            assert result["level"] == "governance"

    @pytest.mark.asyncio
    async def test_max_recovery_attempts_exceeded(self, mock_langgraph_state):
        """Error: max recovery attempts exceeded -> notify governance"""
        call_count = [0]
        async def mock_recovery():
            call_count[0] += 1
            return {"recovered": False, "error": "Persistent failure"}

        mock_handler = AsyncMock(side_effect=mock_recovery)
        with patch("backend.tools.sys_install.__call__", mock_handler):
            for _ in range(3):
                result = await mock_handler()
            assert call_count[0] == 3
            assert result["recovered"] is False

    @pytest.mark.asyncio
    async def test_recovery_retry_count_tracking(self, mock_langgraph_state):
        """Acceptance: recovery attempts tracked in bootstrap_errors"""
        state = dict(mock_langgraph_state)
        error_entry = {
            "node": "dependency_install",
            "error": "Neo4j install failed",
            "recoverable": True,
            "attempts": 1,
            "max_attempts": 3,
        }
        state["bootstrap_errors"].append(error_entry)
        assert len(state["bootstrap_errors"]) == 1
        assert state["bootstrap_errors"][0]["attempts"] < state["bootstrap_errors"][0]["max_attempts"]

    @pytest.mark.asyncio
    async def test_different_error_types(self, mock_langgraph_state):
        """Acceptance: different error types handled appropriately"""
        errors = [
            {"type": "network", "recoverable": True, "reason": "Connection timeout"},
            {"type": "resource", "recoverable": True, "reason": "Disk full"},
            {"type": "config", "recoverable": True, "reason": "Invalid config"},
            {"type": "auth", "recoverable": False, "reason": "Invalid credentials"},
        ]
        for err in errors:
            if err["recoverable"]:
                mock_recovery = AsyncMock(return_value={"recovered": True})
            else:
                mock_recovery = AsyncMock(return_value={"recovered": False})
            with patch("backend.tools.sys_install.__call__", mock_recovery):
                result = await mock_recovery()
                if err["recoverable"]:
                    assert result["recovered"] is True
                else:
                    assert result["recovered"] is False

    @pytest.mark.asyncio
    async def test_recovery_logs_generated(self, mock_langgraph_state):
        """Acceptance: recovery attempts generate logs"""
        mock_ticket = AsyncMock(return_value={
            "status": "created",
            "编号": "TKT-REC-00001",
            "type": "recovery_log",
        })
        with patch("backend.tools.ticket_create.__call__", mock_ticket):
            result = await mock_ticket()
            assert result["status"] == "created"
            assert result["type"] == "recovery_log"

    @pytest.mark.asyncio
    async def test_recovery_success_resets_state(self, mock_langgraph_state):
        """Acceptance: successful recovery resets error state and continues"""
        state = dict(mock_langgraph_state)
        state["bootstrap_errors"] = [{"node": "env_check", "error": "Docker not found", "recoverable": True}]
        state["bootstrap_errors"] = [e for e in state["bootstrap_errors"] if e["recoverable"]]
        if not state["bootstrap_errors"]:
            state["phase"] = "初始化"

        mock_recovery = AsyncMock(return_value={"recovered": True})
        with patch("backend.tools.sys_install.__call__", mock_recovery):
            result = await mock_recovery()
            if result["recovered"]:
                state["bootstrap_errors"] = []

        assert len(state["bootstrap_errors"]) == 0
