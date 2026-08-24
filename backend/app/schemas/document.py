from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DocumentStatus = Literal["uploaded", "processing", "completed", "failed"]
IndexingStatus = Literal["not_indexed", "indexing", "indexed", "failed"]


class DocumentResponse(BaseModel):
    id: int
    deal_id: int
    filename: str
    original_filename: str
    file_type: str
    file_size: int = Field(ge=0)
    processing_status: DocumentStatus
    error_message: str | None = None
    indexing_status: IndexingStatus = "not_indexed"
    indexing_error: str | None = None
    uploaded_at: datetime
    processed_at: datetime | None = None
    indexed_at: datetime | None = None
    extraction_metadata: dict | None = None

    model_config = ConfigDict(from_attributes=True)


class DocumentDetailResponse(DocumentResponse):
    extracted_text_preview: str | None = None
    preview_truncated: bool = False


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    message: str


class DeleteDocumentResponse(BaseModel):
    success: bool
    message: str


class DocumentIndexResponse(BaseModel):
    document_id: int
    indexing_status: IndexingStatus
    indexed_at: datetime | None = None
    indexing_error: str | None = None
    chunk_count: int = 0
    message: str


class DocumentIndexStatusResponse(BaseModel):
    document_id: int
    indexing_status: IndexingStatus
    indexed_at: datetime | None = None
    indexing_error: str | None = None
