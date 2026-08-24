from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    deal_id: int = Field(gt=0)
    question: str = Field(min_length=1, max_length=2000)


class ChatSource(BaseModel):
    document_id: int
    filename: str
    chunk_index: int
    excerpt: str


class ChatResponse(BaseModel):
    deal_id: int
    question: str
    answer: str
    sources: list[ChatSource]


class AiStatusResponse(BaseModel):
    provider: str
    ollama: str
    llm_model: str
    embedding_model: str
    vector_store: str
