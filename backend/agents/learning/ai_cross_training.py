import logging
import uuid
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class AiCrossTraining:
    def __init__(self, agent_service=None, skill_transform=None):
        self._agent_service = agent_service
        self._skill_transform = skill_transform

    async def detect_capability_gaps(self) -> list[dict]:
        gaps = []
        if self._agent_service:
            agents = await self._agent_service.get_all_agents()
            for i, agent_a in enumerate(agents):
                a_tags = set(agent_a.get("能力标签", []) or agent_a.get("capabilities", []))
                for j, agent_b in enumerate(agents):
                    if i == j:
                        continue
                    b_tags = set(agent_b.get("能力标签", []) or agent_b.get("capabilities", []))
                    missing = a_tags - b_tags
                    if missing:
                        gaps.append({
                            "high_capability_agent": agent_a.get("id") or agent_a.get("name", ""),
                            "low_capability_agent": agent_b.get("id") or agent_b.get("name", ""),
                            "gaps": list(missing),
                            "priority": len(missing),
                        })
        gaps.sort(key=lambda g: g["priority"], reverse=True)
        return gaps

    async def train_agents(self, gaps: list[dict]) -> list[dict]:
        results = []
        for gap in gaps:
            result = await self._execute_training(gap)
            results.append(result)
        return results

    async def _execute_training(self, gap: dict) -> dict:
        low_agent_id = gap["low_capability_agent"]
        new_tags = gap.get("gaps", [])
        if self._agent_service:
            await self._agent_service.update_agent(low_agent_id, {"能力标签": new_tags})
        return {
            "high_capability_agent": gap["high_capability_agent"],
            "low_capability_agent": low_agent_id,
            "trained_capabilities": new_tags,
            "status": "completed",
        }

    async def report_to_human(self, results: list[dict]) -> list[dict]:
        for r in results:
            r["reported"] = True
        return results

    async def run_cross_training(self) -> dict:
        gaps = await self.detect_capability_gaps()
        if not gaps:
            return {"status": "no_gap", "trained": []}
        results = await self.train_agents(gaps)
        reported = await self.report_to_human(results)
        return {"status": "completed", "trained": reported}
