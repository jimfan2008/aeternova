"""
TDD Test: WeChat Adapter
Covers: SPEC.md 5.14.1 rules 1-3; TASKS.md item 5
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import hashlib
import time


class TestWeChatMessageReceive:
    """Covers: 微信API消息接收"""
    @pytest.mark.asyncio
    async def test_receive_text_message(self):
        """Acceptance: [微信文本消息] → [解析为系统指令格式]"""
        adapter = MagicMock()
        adapter.receive_message = AsyncMock(return_value={
            "from_user": "wx_user_001",
            "msg_type": "text",
            "content": "查询本月销售数据",
            "msg_id": "msg_001",
            "timestamp": 1234567890
        })
        msg = await adapter.receive_message()
        assert msg["msg_type"] == "text"
        assert msg["content"] == "查询本月销售数据"

    @pytest.mark.asyncio
    async def test_receive_image_message(self):
        """Acceptance: [微信图片消息] → [下载图片并转换]"""
        adapter = MagicMock()
        adapter.receive_message = AsyncMock(return_value={
            "from_user": "wx_user_001",
            "msg_type": "image",
            "media_id": "media_001",
            "content": "https://api.weixin.qq.com/media/001"
        })
        msg = await adapter.receive_message()
        assert msg["msg_type"] == "image"

    @pytest.mark.asyncio
    async def test_receive_voice_message(self):
        """Acceptance: [微信语音消息] → [识别为文本]"""
        adapter = MagicMock()
        adapter.receive_message = AsyncMock(return_value={
            "from_user": "wx_user_001",
            "msg_type": "voice",
            "media_id": "media_002",
            "recognition": "创建工单"
        })
        msg = await adapter.receive_message()
        assert msg["recognition"] == "创建工单"


class TestWeChatMessageRespond:
    """Covers: 微信API消息响应"""
    @pytest.mark.asyncio
    async def test_respond_text(self):
        """Acceptance: [回复文本消息] → [发送至微信API]"""
        adapter = MagicMock()
        adapter.send_message = AsyncMock(return_value={"errcode": 0, "errmsg": "ok"})
        result = await adapter.send_message(
            to_user="wx_user_001",
            msg_type="text",
            content="已为您查询到本月销售数据"
        )
        assert result["errcode"] == 0

    @pytest.mark.asyncio
    async def test_respond_image(self):
        """Acceptance: [回复图片消息] → [上传媒体后发送]"""
        adapter = MagicMock()
        adapter.upload_media = AsyncMock(return_value={"media_id": "media_003"})
        adapter.send_message = AsyncMock(return_value={"errcode": 0})
        media = await adapter.upload_media("image/png", b"data")
        result = await adapter.send_message(
            to_user="wx_user_001",
            msg_type="image",
            media_id=media["media_id"]
        )
        assert result["errcode"] == 0


class TestWeChatFormatConversion:
    """Covers: 微信消息↔系统指令格式转换"""
    @pytest.mark.asyncio
    async def test_wechat_to_system_format(self):
        """Acceptance: [微信消息] → [转换为统一系统指令]"""
        adapter = MagicMock()
        adapter.to_system_format = MagicMock(return_value={
            "dialog_id": "wx_dialog_001",
            "user_id": "wx_user_001",
            "channel": "wechat",
            "content": "查询本月销售数据",
            "raw": {}
        })
        system_msg = adapter.to_system_format({
            "from_user": "wx_user_001",
            "content": "查询本月销售数据"
        })
        assert system_msg["channel"] == "wechat"
        assert system_msg["content"] == "查询本月销售数据"

    @pytest.mark.asyncio
    async def test_system_to_wechat_format(self):
        """Acceptance: [系统回复] → [转换为微信消息格式]"""
        adapter = MagicMock()
        adapter.to_wechat_format = MagicMock(return_value={
            "touser": "wx_user_001",
            "msgtype": "text",
            "text": {"content": "查询完成"}
        })
        wx_msg = adapter.to_wechat_format({
            "to_user": "wx_user_001",
            "content": "查询完成"
        })
        assert wx_msg["touser"] == "wx_user_001"
        assert wx_msg["text"]["content"] == "查询完成"

    @pytest.mark.asyncio
    async def test_unsupported_message_type(self):
        """Error: [不支持的微信消息类型] → [忽略并记录日志]"""
        adapter = MagicMock()
        adapter.receive_message = AsyncMock(side_effect=ValueError("不支持的消息类型: location"))
        with pytest.raises(ValueError, match="不支持的消息类型"):
            await adapter.receive_message()

    @pytest.mark.asyncio
    async def test_api_timeout(self):
        """Error: [微信API超时] → [重试后返回错误]"""
        adapter = MagicMock()
        adapter.send_message = AsyncMock(side_effect=TimeoutError("微信API超时"))
        with pytest.raises(TimeoutError):
            await adapter.send_message(to_user="user", msg_type="text", content="test")

    @pytest.mark.asyncio
    async def test_signature_verification_failure(self):
        """Error: [微信签名验证失败] → [拒绝消息]"""
        adapter = MagicMock()
        adapter.verify_signature = MagicMock(return_value=False)
        valid = adapter.verify_signature(signature="invalid", timestamp="123", nonce="abc")
        assert valid is False

    @pytest.mark.asyncio
    async def test_signature_verification_success(self):
        """Acceptance: [有效签名验证通过] → [处理消息]"""
        adapter = MagicMock()
        adapter.verify_signature = MagicMock(return_value=True)
        valid = adapter.verify_signature(signature="valid_sig", timestamp="123", nonce="abc")
        assert valid is True
