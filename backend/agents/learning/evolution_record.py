import logging
import uuid
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class EvolutionRecord:
    def __init__(self):
        self._records: list[dict] = []

    async def record_trajectory(self, skill_id: str, change_content: str, source: str) -> dict:
        record = {
            "id": str(uuid.uuid4()),
            "skill_id": skill_id,
            "change_content": change_content,
            "source": source,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self._records.append(record)
        return record

    async def query_by_time(self, start_time: str, end_time: str) -> list[dict]:
        results = []
        for record in self._records:
            ts = record.get("timestamp", "")
            if start_time <= ts <= end_time:
                results.append(record)
        return sorted(results, key=lambda r: r["timestamp"])

    async def query_by_skill(self, skill_id: str) -> list[dict]:
        return [r for r in self._records if r.get("skill_id") == skill_id]

    async def get_all_records(self) -> list[dict]:
        return list(self._records)
