from __future__ import annotations

from app.config import get_settings
from app.services.ollama_service import OllamaService


class AIProviderError(RuntimeError):
    pass


def get_ai_provider() -> OllamaService:
    provider = get_settings().ai_provider.lower()
    if provider == "ollama":
        return OllamaService()
    raise AIProviderError(f"Unsupported AI provider '{provider}'.")
