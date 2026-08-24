from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.deal import Deal
from app.schemas.chat import ChatRequest, ChatResponse, ChatSource
from app.services.groq_service import GroqError
from app.services.ollama_service import OllamaError
from app.services.rag_service import RagError, RagService
from app.services.vector_store import VectorStoreError

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def ask_question(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    if not db.get(Deal, payload.deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")

    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Question cannot be empty.")

    try:
        result = RagService().answer_question(deal_id=payload.deal_id, question=question)
    except (OllamaError, GroqError, VectorStoreError, RagError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    return ChatResponse(
        deal_id=payload.deal_id,
        question=question,
        answer=result.answer,
        sources=[
            ChatSource(
                document_id=source.document_id,
                filename=source.filename,
                chunk_index=source.chunk_index,
                excerpt=source.excerpt,
            )
            for source in result.sources
        ],
    )
