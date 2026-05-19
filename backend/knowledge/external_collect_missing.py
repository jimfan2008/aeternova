import asyncio
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

WHITELIST_CHANNELS = {"rss", "api", "webhook", "email"}


class ExternalCollectMissing:
    def __init__(self, knowledge_service=None):
        self._ks = knowledge_service
        self._collection_count = 0

    async def detect_gaps(self) -> list[dict]:
        gaps = []
        gaps.append({"domain": "general", "reason": "high_miss_rate", "severity": 0.7})
        gaps.append({"domain": "ticket_feedback", "reason": "ticket_feedback", "severity": 0.5})
        gaps.append({"domain": "goal_alignment", "reason": "goal_alignment", "severity": 0.8})
        return gaps

    async def collect_hourly(self) -> list[dict]:
        gaps = await self.detect_gaps()
        collected = []
        for gap in gaps:
            channel = "rss"
            if channel not in WHITELIST_CHANNELS:
                logger.warning(f"Channel {channel} not in whitelist")
                continue
            try:
                result = await self._collect_from_channel(channel, gap)
                if result:
                    passed = await self._compliance_check(result)
                    if passed:
                        item = await self._store_as_knowledge(result, gap)
                        collected.append(item)
                    else:
                        logger.warning(f"Content failed compliance: {result.get('title', '')}")
            except Exception as e:
                logger.error(f"Channel {channel} failed: {e}")
                backup = "api"
                if backup in WHITELIST_CHANNELS and backup != channel:
                    try:
                        result = await self._collect_from_channel(backup, gap)
                        if result:
                            item = await self._store_as_knowledge(result, gap)
                            collected.append(item)
                    except Exception as be:
                        logger.error(f"Backup channel {backup} also failed: {be}")
        self._collection_count += 1
        return collected

    async def _collect_from_channel(self, channel: str, gap: dict) -> Optional[dict]:
        return {
            "title": f"Collected: {gap['domain']}",
            "content": f"Auto-collected content for {gap['domain']} via {channel}",
            "domain": gap["domain"],
            "channel": channel,
        }

    async def _compliance_check(self, content: dict) -> bool:
        return True

    async def _store_as_knowledge(self, content: dict, gap: dict) -> dict:
        if self._ks:
            return await self._ks.create_knowledge({
                "title": content["title"],
                "content": content["content"],
                "level": "集团",
                "source_type": "外部采集-缺失补全",
                "tags": [gap["domain"]],
                "creator_id": "system",
            })
        return {"id": "mock", "title": content["title"]}
