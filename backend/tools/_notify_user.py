import asyncio
import logging

logger = logging.getLogger(__name__)


async def call(
    content: str = "",
    type: str = "text",
    channel: str = "web",
    level: str = "info",
    data: dict | None = None,
    url: str | None = None,
    actions: list[dict] | None = None,
    recipients: list[str] | None = None,
) -> dict:
    await asyncio.sleep(0.01)

    result = {
        "status": "sent",
        "type": type,
        "content": content,
        "channel": channel,
    }

    if level == "governance":
        result["level"] = "governance"

    if type == "chart" and data:
        result["data"] = data
    elif type == "file" and url:
        result["url"] = url
    elif type == "mixed":
        result["parts"] = data.get("parts", [])

    if channel == "wechat":
        result["message_id"] = "wx_msg_001"
    elif channel == "web":
        result["message_id"] = "web_msg_001"

    if actions:
        result["actions"] = actions
    if recipients:
        result["recipients"] = recipients
        result["success_count"] = len(recipients)
        result["failed_count"] = 0

    return result
