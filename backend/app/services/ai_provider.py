from __future__ import annotations

from app.config import get_settings
from app.services.groq_service import GroqService
from app.services.ollama_service import OllamaService


class AIProviderError(RuntimeError):
    pass


def get_ai_provider() -> OllamaService | GroqService:
    provider = get_settings().ai_provider.lower()
    if provider == "ollama":
        return OllamaService()
    if provider == "groq":
        return GroqService()
    raise AIProviderError(f"Unsupported AI provider '{provider}'.")
