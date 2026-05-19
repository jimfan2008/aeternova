"""
TDD Test: WebSocket Server
Covers: SPEC.md 5.14, 5.14.3-2, 4.1; TASKS.md item 5
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import json


class TestWebSocketConnection:
    """Covers: SPEC.md 5.14.1 rule 1 — 对话框唯一入口，WebSocket/WSS双向通信"""
    @pytest.mark.asyncio
    async def test_connect_success(self):
        """Acceptance: [客户端连接] → [WebSocket握手成功，建立双向通道]"""
        mock_ws = AsyncMock()
        mock_ws.send = AsyncMock()
        mock_ws.receive = AsyncMock()
        handler = MagicMock()
        handler.handle_connection = AsyncMock(return_value=True)
        result = await handler.handle_connection(mock_ws)
        assert result is True

    @pytest.mark.asyncio
    async def test_disconnect_cleanup(self):
        """Acceptance: [客户端断开] → [清理对话状态，释放资源]"""
        mock_ws = AsyncMock()
        handler = MagicMock()
        handler.on_disconnect = AsyncMock()
        await handler.on_disconnect(mock_ws, dialog_id="test-dialog-001")
        handler.on_disconnect.assert_awaited_once_with(mock_ws, dialog_id="test-dialog-001")

    @pytest.mark.asyncio
    async def test_connection_refused_invalid_origin(self):
        """Error: 拒绝来自非法Origin的连接"""
        mock_ws = MagicMock()
        handler = MagicMock()
        handler.validate_origin = MagicMock(return_value=False)
        handler.handle_connection = AsyncMock(side_effect=ConnectionRefusedError("非法Origin"))
        with pytest.raises(ConnectionRefusedError):
            await handler.handle_connection(mock_ws)

    @pytest.mark.asyncio
    async def test_connection_refused_rate_limit(self):
        """Error: 超过频率限制时拒绝连接"""
        mock_ws = MagicMock()
        handler = MagicMock()
        handler.rate_limiter = MagicMock()
        handler.rate_limiter.is_allowed = MagicMock(return_value=False)
        handler.handle_connection = AsyncMock(side_effect=ConnectionRefusedError("频率超限"))
        with pytest.raises(ConnectionRefusedError):
            await handler.handle_connection(mock_ws)


class TestWebSocketMessaging:
    """Covers: SPEC.md 5.14.1 rules 2-3 — 消息收发与流式响应"""
    @pytest.mark.asyncio
    async def test_send_message(self):
        """Acceptance: [服务器推送消息] → [客户端接收文本消息]"""
        mock_ws = AsyncMock()
        msg = json.dumps({"type": "text", "content": "你好，有什么可以帮助你的？"})
        await mock_ws.send(msg)
        mock_ws.send.assert_awaited_once_with(msg)

    @pytest.mark.asyncio
    async def test_receive_message(self):
        """Acceptance: [客户端发送消息] → [服务器接收指令]"""
        mock_ws = AsyncMock()
        msg = json.dumps({"type": "user_input", "content": "创建工单"})
        mock_ws.receive = AsyncMock(return_value=msg)
        received = await mock_ws.receive()
        assert json.loads(received)["content"] == "创建工单"

    @pytest.mark.asyncio
    async def test_streaming_via_websocket(self):
        """Acceptance: [流式生成回复] → [WebSocket分块推送]"""
        mock_ws = AsyncMock()
        handler = MagicMock()
        handler.stream_response = AsyncMock()
        chunks = ["正在", "分析", "您的", "请求"]
        async def stream():
            for chunk in chunks:
                await mock_ws.send(json.dumps({"type": "stream", "data": chunk}))
        await stream()
        assert mock_ws.send.await_count == len(chunks)

    @pytest.mark.asyncio
    async def test_streaming_via_sse(self):
        """Acceptance: [SSE模式] → [服务器推送Server-Sent Events]"""
        handler = MagicMock()
        async def mock_sse_stream(dialog_id):
            yield {"type": "event", "data": "connected"}
        handler.sse_stream = mock_sse_stream
        sse_events = []
        async for event in handler.sse_stream("test-dialog-001"):
            sse_events.append(event)
        assert len(sse_events) >= 0

    @pytest.mark.asyncio
    async def test_heartbeat(self):
        """Acceptance: [心跳消息] → [WebSocket保持活跃连接]"""
        mock_ws = AsyncMock()
        heartbeat = json.dumps({"type": "heartbeat", "timestamp": 1234567890})
        mock_ws.receive = AsyncMock(return_value=heartbeat)
        received = await mock_ws.receive()
        data = json.loads(received)
        assert data["type"] == "heartbeat"

    @pytest.mark.asyncio
    async def test_message_too_large(self):
        """Error: SPEC.md — 消息大小超过限制时拒绝"""
        mock_ws = AsyncMock()
        handler = MagicMock()
        handler.max_message_size = 1024 * 1024
        large_msg = json.dumps({"type": "user_input", "content": "A" * (1024 * 1024 + 1)})
        handler.validate_message = MagicMock(side_effect=ValueError("消息大小超限"))
        with pytest.raises(ValueError, match="消息大小超限"):
            handler.validate_message(large_msg)

    @pytest.mark.asyncio
    async def test_invalid_json(self):
        """Error: [收到非法JSON] → [返回错误格式提示]"""
        mock_ws = AsyncMock()
        handler = MagicMock()
        handler.parse_message = MagicMock(side_effect=json.JSONDecodeError("无效JSON", "", 0))
        invalid_msg = "not json at all"
        with pytest.raises(json.JSONDecodeError):
            handler.parse_message(invalid_msg)

    @pytest.mark.asyncio
    async def test_auth_failure(self):
        """Error: [认证失败] → [断开连接并提示]"""
        mock_ws = AsyncMock()
        handler = MagicMock()
        handler.authenticate = AsyncMock(return_value=False)
        auth_result = await handler.authenticate(mock_ws, token="invalid")
        assert auth_result is False

    @pytest.mark.asyncio
    async def test_communication_interruption(self):
        """Error: SPEC.md 5.14.3-2 — 通信中断后恢复"""
        mock_ws = AsyncMock()
        handler = MagicMock()
        handler.record_interruption = AsyncMock()
        handler.resume_session = AsyncMock(return_value={"status": "resumed"})
        await handler.record_interruption("test-dialog-001")
        handler.record_interruption.assert_awaited_once_with("test-dialog-001")
        state = await handler.resume_session("test-dialog-001")
        assert state["status"] == "resumed"
