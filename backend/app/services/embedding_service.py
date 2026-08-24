from __future__ import annotations

from app.services.ai_provider import get_ai_provider
from app.services.ollama_service import OllamaService


class EmbeddingService:
    def __init__(self, ollama: OllamaService | None = None) -> None:
        self.ollama = ollama or get_ai_provider()

    def embed_text(self, text: str) -> list[float]:
        return self.ollama.embedding(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(text) for text in texts]
