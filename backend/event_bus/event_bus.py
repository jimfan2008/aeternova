from typing import Any, Callable
from collections import defaultdict
import asyncio
import json
import uuid


TOPICS = [
    "heartbeat",
    "task_status",
    "budget_alert",
    "anomaly",
    "knowledge_change",
    "org_change",
    "approval",
]


class EventBus:
    def __init__(self):
        self._topics: dict[str, list[dict]] = {t: [] for t in TOPICS}
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)
        self._consumer_groups: dict[str, dict[str, list[Callable]]] = defaultdict(lambda: defaultdict(list))
        self._partitions: dict[str, int] = {t: 3 for t in TOPICS}

    async def create_topic(self, topic: str, partitions: int = 3) -> dict:
        if topic not in self._topics:
            self._topics[topic] = []
            self._partitions[topic] = partitions
        return {"topic": topic, "partitions": partitions, "created": True}

    async def publish(self, topic: str, event: dict, partition_key: str | None = None) -> dict:
        if topic not in self._topics:
            raise ValueError(f"Topic不存在: {topic}")
        event_id = f"evt-{uuid.uuid4().hex[:8]}"
        event["event_id"] = event_id
        event["topic"] = topic
        if partition_key:
            event["partition_key"] = partition_key
        self._topics[topic].append(event)
        for sub in self._subscribers.get(topic, []):
            await sub(event)
        for group, members in self._consumer_groups.get(topic, {}).items():
            for member in members:
                await member(event)
        return {"event_id": event_id, "topic": topic, "published": True}

    async def subscribe(self, topic: str, handler: Callable) -> dict:
        self._subscribers[topic].append(handler)
        return {"topic": topic, "subscribed": True}

    async def subscribe_group(self, topic: str, group_id: str, handler: Callable) -> dict:
        self._consumer_groups[topic][group_id].append(handler)
        return {"topic": topic, "group_id": group_id, "subscribed": True}

    async def get_topic_events(self, topic: str) -> list[dict]:
        return list(self._topics.get(topic, []))

    async def get_topics(self) -> list[str]:
        return list(self._topics.keys())


_bus = EventBus()


async def get_event_bus() -> EventBus:
    return _bus


async def initialize_topics() -> dict:
    results = {}
    for topic in TOPICS:
        result = await _bus.create_topic(topic)
        results[topic] = result
    return results
