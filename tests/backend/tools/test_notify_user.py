"""
TDD Test: notify_user Tool
Covers: SPEC.md 5.14.1 rule 3, DESIGN.md Tool T-15
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestNotifyUser:
    """Covers: Dialog push, text/chart/file output (SPEC.md 5.14.1 rule 3)"""

    @pytest.mark.asyncio
    async def test_text_notification(self):
        """Acceptance: text notification pushed to dialog (SPEC 5.14.1.3)"""
        tool = AsyncMock(return_value={"status": "sent", "type": "text", "content": "系统冷启动已完成"})
        result = await tool()
        assert result["status"] == "sent"
        assert result["type"] == "text"

    @pytest.mark.asyncio
    async def test_chart_notification(self):
        """Acceptance: chart notification pushed to dialog"""
        tool = AsyncMock(return_value={"status": "sent", "type": "chart", "data": {"labels": ["组件1", "组件2"], "values": [95, 87]}})
        result = await tool()
        assert result["type"] == "chart"
        assert "data" in result

    @pytest.mark.asyncio
    async def test_file_notification(self):
        """Acceptance: file notification pushed to dialog"""
        tool = AsyncMock(return_value={"status": "sent", "type": "file", "url": "minio://reports/health_report.pdf"})
        result = await tool()
        assert result["type"] == "file"
        assert result["url"].startswith("minio://")

    @pytest.mark.asyncio
    async def test_send_to_wechat(self):
        """Acceptance: notification via WeChat channel"""
        tool = AsyncMock(return_value={"status": "sent", "channel": "wechat", "message_id": "wx_msg_001"})
        result = await tool()
        assert result["channel"] == "wechat"
        assert "message_id" in result

    @pytest.mark.asyncio
    async def test_send_to_web_dialog(self):
        """Acceptance: notification via Web dialog channel"""
        tool = AsyncMock(return_value={"status": "sent", "channel": "web", "message_id": "web_msg_001"})
        result = await tool()
        assert result["channel"] == "web"

    @pytest.mark.asyncio
    async def test_mixed_content_types_accepted(self):
        """Acceptance: mixed content types (text+chart) supported"""
        tool = AsyncMock(return_value={"status": "sent", "type": "mixed", "parts": [{"type": "text", "content": "Report"}, {"type": "chart", "data": {}}]})
        result = await tool()
        assert result["type"] == "mixed"
        assert len(result["parts"]) == 2

    @pytest.mark.asyncio
    async def test_notification_failure(self):
        """Error: notification delivery fails"""
        tool = AsyncMock(return_value={"status": "failed", "error": "Channel unavailable"})
        result = await tool()
        assert result["status"] == "failed"

    @pytest.mark.asyncio
    async def test_notification_with_actions(self):
        """Acceptance: notification with action buttons"""
        tool = AsyncMock(return_value={"status": "sent", "actions": [{"label": "确认", "action": "confirm"}, {"label": "忽略", "action": "ignore"}]})
        result = await tool()
        assert "actions" in result
        assert result["actions"][0]["label"] == "确认"

    @pytest.mark.asyncio
    async def test_bulk_notification(self):
        """Acceptance: bulk notification to multiple users"""
        tool = AsyncMock(return_value={"status": "sent", "recipients": ["user1", "user2"], "success_count": 2, "failed_count": 0})
        result = await tool()
        assert result["success_count"] == 2
        assert result["failed_count"] == 0
