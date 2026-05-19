import logging
import uuid
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = ["pdf", "docx", "txt", "md"]
SUPPORTED_FORMATS_DISPLAY = "PDF/DOCX/TXT/MD"


class HumanTraining:
    def __init__(self, agent_service=None, llm=None):
        self._agent_service = agent_service
        self._llm = llm

    async def train_from_material(self, agent_id: str, file_path: str, file_format: str, training_goal: str) -> dict:
        if file_format.lower() not in SUPPORTED_FORMATS:
            return await self._reject_unsupported(file_format)
        content = await self._read_file(file_path, file_format)
        result = await self._process_training(agent_id, content, training_goal)
        return result

    async def _reject_unsupported(self, file_format: str) -> dict:
        return {
            "status": "rejected",
            "error": f"Format not supported, supported formats: {SUPPORTED_FORMATS_DISPLAY}",
            "submitted_format": file_format,
        }

    async def _read_file(self, file_path: str, file_format: str) -> str:
        return f"Content from {file_path}"

    async def _process_training(self, agent_id: str, content: str, training_goal: str) -> dict:
        if self._agent_service:
            await self._agent_service.update_agent(agent_id, {"能力标签": ["trained"]})
        return {
            "agent_id": agent_id,
            "training_goal": training_goal,
            "status": "completed",
            "result": f"Training completed for {agent_id} with goal: {training_goal}",
            "completed_at": datetime.utcnow().isoformat(),
        }
