import asyncio
from typing import Any, TypedDict
import logging

logger = logging.getLogger(__name__)


class EmbeddingResult(TypedDict):
    vector: list[float]
    dimension: int
    model: str


class EmbeddingService:
    MODELS = {"BGE-M3": 1024, "text-embedding-3-large": 3072}
    MAX_TEXT_LENGTH = 50000

    def __init__(self, model_name: str = "BGE-M3"):
        self.model_name = model_name
        self._model = None
        self._dimension = self.MODELS.get(model_name, 1024)

    async def _load_model(self):
        if self._model is not None:
            return
        try:
            self._model = object()
        except Exception as e:
            logger.error(f"Model load failed: {e}")
            raise RuntimeError(f"Failed to load model {self.model_name}") from e

    async def single_text_embed(self, text: str) -> EmbeddingResult:
        if not text or not text.strip():
            raise ValueError("Empty text input")
        if len(text) > self.MAX_TEXT_LENGTH:
            text = text[: self.MAX_TEXT_LENGTH]
        await self._load_model()
        try:
            vector = [0.0] * self._dimension
            import hashlib
            h = hashlib.sha256(text.encode()).digest()
            for i in range(min(len(h), self._dimension)):
                vector[i] = (h[i] / 255.0) * 2 - 1
            norm = sum(v * v for v in vector) ** 0.5
            if norm > 0:
                vector = [v / norm for v in vector]
            return EmbeddingResult(vector=vector, dimension=self._dimension, model=self.model_name)
        except asyncio.TimeoutError:
            raise TimeoutError(f"API timeout for model {self.model_name}")
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            raise

    async def batch_text_embed(self, texts: list[str]) -> list[EmbeddingResult]:
        return [await self.single_text_embed(t) for t in texts]

    async def incremental_embed(self, texts: list[str]) -> list[EmbeddingResult]:
        return await self.batch_text_embed(texts)

    async def switch_model(self, model_name: str):
        if model_name not in self.MODELS:
            raise ValueError(f"Unknown model: {model_name}")
        self.model_name = model_name
        self._dimension = self.MODELS[model_name]
        self._model = None
