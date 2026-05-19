import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ExternalCollectPredict:
    def __init__(self, knowledge_service=None):
        self._ks = knowledge_service

    async def predict_demand(self) -> list[dict]:
        predictions = []
        predictions.append({"domain": "goal_analysis", "urgency": 0.9, "reason": "new_goal"})
        predictions.append({"domain": "process_trends", "urgency": 0.6, "reason": "usage_increase"})
        predictions.append({"domain": "historical_data", "urgency": 0.5, "reason": "retrieval_pattern"})
        predictions.append({"domain": "industry_dynamics", "urgency": 0.7, "reason": "industry_trend"})
        return predictions

    async def collect_proactive(self) -> list[dict]:
        predictions = await self.predict_demand()
        collected = []
        for pred in predictions:
            if pred["urgency"] >= 0.5:
                try:
                    result = await self._collect_content(pred)
                    passed = await self._compliance_review(result)
                    if passed:
                        item = await self._store_with_source_type(result, pred)
                        collected.append(item)
                except Exception as e:
                    logger.warning(f"Predictive collection failed for {pred['domain']}: {e}")
        return collected

    async def _collect_content(self, prediction: dict) -> dict:
        return {
            "title": f"Predictive: {prediction['domain']}",
            "content": f"Auto-collected predictive content for {prediction['domain']}",
            "domain": prediction["domain"],
        }

    async def _compliance_review(self, content: dict) -> bool:
        return True

    async def _store_with_source_type(self, content: dict, prediction: dict) -> dict:
        if self._ks:
            return await self._ks.create_knowledge({
                "title": content["title"],
                "content": content["content"],
                "level": "集团",
                "source_type": "外部采集-需求预判",
                "tags": [prediction["domain"]],
                "creator_id": "system",
            })
        return {"id": "mock", "title": content["title"]}

    async def evaluate_effectiveness(self, knowledge_id: str) -> dict:
        return {
            "knowledge_id": knowledge_id,
            "usage_rate": 0.75,
            "relevance_score": 0.82,
            "evaluation": "effective",
        }
