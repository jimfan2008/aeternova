import hashlib
import time
import xml.etree.ElementTree as ET
import logging
from enum import Enum

import httpx

logger = logging.getLogger(__name__)

TEXT_MSG = "text"
IMAGE_MSG = "image"
VOICE_MSG = "voice"
SUPPORTED_MSG_TYPES = {TEXT_MSG, IMAGE_MSG, VOICE_MSG}


class WeChatMessageType(Enum):
    TEXT = "text"
    IMAGE = "image"
    VOICE = "voice"


class SignatureVerificationError(Exception):
    pass


class UnsupportedMessageTypeError(Exception):
    pass


class WeChatAdapter:
    def __init__(self, token: str, app_id: str, app_secret: str):
        self.token = token
        self.app_id = app_id
        self.app_secret = app_secret
        self._http_client: httpx.AsyncClient | None = None

    async def ensure_client(self):
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client

    async def close(self):
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None

    def verify_signature(self, signature: str, timestamp: str, nonce: str) -> bool:
        parts = sorted([self.token, timestamp, nonce])
        joined = "".join(parts)
        expected = hashlib.sha1(joined.encode("utf-8")).hexdigest()
        return expected == signature

    def parse_message_xml(self, xml_data: str) -> dict:
        root = ET.fromstring(xml_data)
        msg_type = root.findtext("MsgType", "")

        if msg_type not in SUPPORTED_MSG_TYPES:
            raise UnsupportedMessageTypeError(f"不支持的微信消息类型: {msg_type}")

        parsed = {
            "from_user": root.findtext("FromUserName", ""),
            "to_user": root.findtext("ToUserName", ""),
            "create_time": int(root.findtext("CreateTime", "0")),
            "msg_id": root.findtext("MsgId", ""),
            "msg_type": msg_type,
        }

        if msg_type == TEXT_MSG:
            parsed["content"] = root.findtext("Content", "")
        elif msg_type == IMAGE_MSG:
            parsed["pic_url"] = root.findtext("PicUrl", "")
            parsed["media_id"] = root.findtext("MediaId", "")
        elif msg_type == VOICE_MSG:
            parsed["media_id"] = root.findtext("MediaId", "")
            parsed["format"] = root.findtext("Format", "")
            parsed["recognition"] = root.findtext("Recognition", "")

        return parsed

    def convert_to_command(self, wechat_msg: dict) -> dict:
        msg_type = wechat_msg.get("msg_type", "")
        command = {
            "channel": "wechat",
            "user_id": wechat_msg.get("from_user", ""),
            "msg_id": wechat_msg.get("msg_id", ""),
        }

        if msg_type == TEXT_MSG:
            command["type"] = "text"
            command["content"] = wechat_msg.get("content", "")
        elif msg_type == IMAGE_MSG:
            command["type"] = "image"
            command["content"] = f"[图片] {wechat_msg.get('pic_url', '')}"
            command["media_id"] = wechat_msg.get("media_id", "")
        elif msg_type == VOICE_MSG:
            command["type"] = "voice"
            text = wechat_msg.get("recognition", "")
            command["content"] = text or "[语音消息]"
            command["media_id"] = wechat_msg.get("media_id", "")
        else:
            raise UnsupportedMessageTypeError(f"不支持的消息类型: {msg_type}")

        return command

    def build_text_response_xml(self, from_user: str, to_user: str, content: str) -> str:
        timestamp = int(time.time())
        return (
            f"<xml>"
            f"<ToUserName><![CDATA[{from_user}]]></ToUserName>"
            f"<FromUserName><![CDATA[{to_user}]]></FromUserName>"
            f"<CreateTime>{timestamp}</CreateTime>"
            f"<MsgType><![CDATA[text]]></MsgType>"
            f"<Content><![CDATA[{content}]]></Content>"
            f"</xml>"
        )

    def build_image_response_xml(self, from_user: str, to_user: str, media_id: str) -> str:
        timestamp = int(time.time())
        return (
            f"<xml>"
            f"<ToUserName><![CDATA[{from_user}]]></ToUserName>"
            f"<FromUserName><![CDATA[{to_user}]]></FromUserName>"
            f"<CreateTime>{timestamp}</CreateTime>"
            f"<MsgType><![CDATA[image]]></MsgType>"
            f"<Image><MediaId><![CDATA[{media_id}]]></MediaId></Image>"
            f"</xml>"
        )

    async def send_response(self, xml_response: str) -> bool:
        client = await self.ensure_client()
        try:
            resp = await client.post(
                f"https://api.weixin.qq.com/cgi-bin/message/custom/send",
                params={"access_token": await self._get_access_token()},
                content=xml_response,
            )
            result = resp.json()
            return result.get("errcode") == 0
        except httpx.TimeoutException:
            logger.error("WeChat API timeout")
            raise
        except Exception as e:
            logger.exception("WeChat send failed")
            raise

    async def _get_access_token(self) -> str:
        client = await self.ensure_client()
        resp = await client.get(
            "https://api.weixin.qq.com/cgi-bin/token",
            params={"grant_type": "client_credential", "appid": self.app_id, "secret": self.app_secret},
        )
        result = resp.json()
        if "access_token" not in result:
            raise RuntimeError(f"获取access_token失败: {result}")
        return result["access_token"]
