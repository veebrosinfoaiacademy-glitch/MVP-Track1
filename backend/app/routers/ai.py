from fastapi import APIRouter

from app.schemas.chat import AiStatusResponse
from app.services.ai_provider import AIProviderError, get_ai_provider
from app.services.ollama_service import OllamaError, OllamaService
from app.services.vector_store import VectorStore

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status", response_model=AiStatusResponse)
def ai_status() -> AiStatusResponse:
    try:
        ollama_status = get_ai_provider().status()
        ollama = ollama_status.ollama
        llm_model = ollama_status.llm_model
        embedding_model = ollama_status.embedding_model
    except (OllamaError, AIProviderError) as exc:
        ollama = str(exc)
        llm_model = "unknown"
        embedding_model = "unknown"

    return AiStatusResponse(
        ollama=ollama,
        llm_model=llm_model,
        embedding_model=embedding_model,
        vector_store=VectorStore().status(),
    )
