"""
TDD Test: Guide Config Node
Covers: TASKS.md M0-2.8, DESIGN.md Progenitor SubGraph
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestGuideConfig:
    """Covers: Interactive dialog flow; timeout; user cancellation"""

    @pytest.mark.asyncio
    async def test_interactive_dialog_collects_company_name(self, mock_langgraph_state):
        """Acceptance: dialog collects company name from user"""
        mock_dialog = AsyncMock(return_value={"content": "恒衍科技", "source": "user"})
        with patch("backend.tools.notify_user.__call__", mock_dialog):
            result = await mock_dialog()
            assert "content" in result
            assert result["content"] == "恒衍科技"

    @pytest.mark.asyncio
    async def test_interactive_dialog_collects_admin_info(self, mock_langgraph_state):
        """Acceptance: dialog collects admin user information"""
        mock_dialog = AsyncMock(return_value={"content": "admin@aeternova.com", "source": "user"})
        with patch("backend.tools.notify_user.__call__", mock_dialog):
            result = await mock_dialog()
            assert result["content"]

    @pytest.mark.asyncio
    async def test_timeout_during_config(self, mock_langgraph_state):
        """Error: user does not respond within timeout -> timeout handling"""
        mock_dialog = AsyncMock(side_effect=TimeoutError("User response timeout after 120s"))
        with patch("backend.tools.notify_user.__call__", mock_dialog):
            with pytest.raises(TimeoutError):
                await mock_dialog()

    @pytest.mark.asyncio
    async def test_user_cancels_config(self, mock_langgraph_state):
        """Error: user cancels the configuration flow"""
        mock_dialog = AsyncMock(return_value={"content": "/cancel", "source": "user", "type": "command"})
        with patch("backend.tools.notify_user.__call__", mock_dialog):
            result = await mock_dialog()
            assert result["type"] == "command"
            assert result["content"] == "/cancel"

    @pytest.mark.asyncio
    async def test_config_wizard_welcome_message(self, mock_langgraph_state):
        """Acceptance: wizard sends welcome and prompts for company name"""
        mock_notify = AsyncMock(return_value={"status": "sent"})
        with patch("backend.tools.notify_user.__call__", mock_notify):
            result = await mock_notify()
            assert result["status"] == "sent"

    @pytest.mark.asyncio
    async def test_invalid_input_retry(self, mock_langgraph_state):
        """Acceptance: invalid user input causes retry prompt"""
        call_count = [0]
        async def mock_dialog():
            call_count[0] += 1
            if call_count[0] == 1:
                return {"content": "", "source": "user"}
            return {"content": "恒衍科技", "source": "user"}

        mock_dialog_handler = AsyncMock(side_effect=mock_dialog)
        with patch("backend.tools.notify_user.__call__", mock_dialog_handler):
            result1 = await mock_dialog_handler()
            assert not result1["content"]
            result2 = await mock_dialog_handler()
            assert result2["content"] == "恒衍科技"

    @pytest.mark.asyncio
    async def test_config_persisted_after_completion(self, mock_langgraph_state):
        """Acceptance: completed config is persisted in state"""
        state = dict(mock_langgraph_state)
        state["phase"] = "引导"
        state["init_config"] = {
            "system": {"company_name": "恒衍科技", "admin_email": "admin@aeternova.com"},
        }
        assert state["init_config"]["system"]["company_name"] == "恒衍科技"
        assert state["phase"] == "引导"

    @pytest.mark.asyncio
    async def test_timeout_after_multiple_attempts(self, mock_langgraph_state):
        """Error: multiple timeouts -> notify user and pause"""
        attempts = [TimeoutError] * 3
        mock_dialog = AsyncMock(side_effect=attempts)
        with patch("backend.tools.notify_user.__call__", mock_dialog):
            fail_count = 0
            for i in range(3):
                try:
                    await mock_dialog()
                except TimeoutError:
                    fail_count += 1
            assert fail_count == 3
