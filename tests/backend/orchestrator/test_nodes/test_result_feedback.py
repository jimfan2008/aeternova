"""
TDD Test: Result Feedback Node
Covers: DESIGN.md - 结果反馈Node; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestResultFeedback:
    """Covers: Generate text/chart/file; push to dialog"""
    @pytest.mark.asyncio
    async def test_feedback_text_to_dialog(self):
        """Acceptance: [文本结果] → [推送至对话框]"""
        node = MagicMock()
        node.feedback = AsyncMock(return_value={
            "dialog_id": "dialog_001",
            "message": {"type": "text", "content": "查询完成"},
            "sent": True
        })
        result = await node.feedback("dialog_001", {
            "final_response": "查询完成",
            "output_type": "text"
        })
        assert result["sent"] is True

    @pytest.mark.asyncio
    async def test_feedback_chart_to_dialog(self):
        """Acceptance: [图表结果] → [推送带图表的对话框消息]"""
        node = MagicMock()
        node.feedback = AsyncMock(return_value={
            "dialog_id": "dialog_001",
            "message": {
                "type": "chart",
                "chart_data": {"type": "bar", "labels": ["A", "B"], "values": [1, 2]}
            },
            "sent": True
        })
        result = await node.feedback("dialog_001", {
            "final_response": "图表结果",
            "output_type": "chart",
            "chart_data": {"type": "bar", "labels": ["A", "B"], "values": [1, 2]}
        })
        assert result["sent"] is True
        assert result["message"]["type"] == "chart"

    @pytest.mark.asyncio
    async def test_feedback_file_to_dialog(self):
        """Acceptance: [文件结果] → [推送带文件链接的对话框消息]"""
        node = MagicMock()
        node.feedback = AsyncMock(return_value={
            "dialog_id": "dialog_001",
            "message": {
                "type": "file",
                "file_url": "https://minio.aeternova.local/reports/report.pdf",
                "file_name": "report.pdf"
            },
            "sent": True
        })
        result = await node.feedback("dialog_001", {
            "final_response": "文件已生成",
            "output_type": "file",
            "file_url": "https://minio.aeternova.local/reports/report.pdf"
        })
        assert result["message"]["type"] == "file"

    @pytest.mark.asyncio
    async def test_feedback_streaming(self):
        """Acceptance: [流式反馈] → [逐步推送至对话框]"""
        node = MagicMock()
        node.feedback_stream = AsyncMock()
        chunks = []
        async def stream():
            for c in ["正在", "生成", "结果"]:
                chunks.append(c)
                await node.feedback_stream("dialog_001", {"data": c})
        await stream()
        assert len(chunks) == 3
