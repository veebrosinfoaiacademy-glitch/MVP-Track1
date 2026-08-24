from fastapi import APIRouter

from app.config import get_settings
from app.schemas.chat import AiStatusResponse
from app.services.ai_provider import AIProviderError, get_ai_provider
from app.services.groq_service import GroqError
from app.services.ollama_service import OllamaError
from app.services.vector_store import VectorStore

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status", response_model=AiStatusResponse)
def ai_status() -> AiStatusResponse:
    try:
        provider_status = get_ai_provider().status()
        ollama = provider_status.ollama
        llm_model = provider_status.llm_model
        embedding_model = provider_status.embedding_model
    except (OllamaError, GroqError, AIProviderError) as exc:
        ollama = str(exc)
        llm_model = "unknown"
        embedding_model = "unknown"

    return AiStatusResponse(
        provider=get_settings().ai_provider,
        ollama=ollama,
        llm_model=llm_model,
        embedding_model=embedding_model,
        vector_store=VectorStore().status(),
    )
