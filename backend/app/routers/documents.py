from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.deal import Deal
from app.models.document import Document
from app.schemas.document import (
    DeleteDocumentResponse,
    DocumentDetailResponse,
    DocumentIndexResponse,
    DocumentIndexStatusResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from app.services.document_indexing_service import DocumentIndexingError, DocumentIndexingService
from app.services.document_processor import DocumentProcessingError, process_document
from app.services.file_storage import FileValidationError, delete_stored_file, ensure_inside_upload_dir, save_upload
from app.services.ollama_service import OllamaError
from app.services.vector_store import VectorStore, VectorStoreError

router = APIRouter(prefix="/documents", tags=["documents"])
logger = logging.getLogger(__name__)

PREVIEW_LENGTH = 5_000


def _metadata(document: Document) -> dict | None:
    if not document.extraction_metadata:
        return None
    try:
        return json.loads(document.extraction_metadata)
    except json.JSONDecodeError:
        return {"raw": document.extraction_metadata}


def _response(document: Document) -> DocumentResponse:
    return DocumentResponse(
        id=document.id,
        deal_id=document.deal_id,
        filename=document.filename,
        original_filename=document.original_filename,
        file_type=document.file_type,
        file_size=document.file_size,
        processing_status=document.processing_status,
        error_message=document.error_message,
        indexing_status=document.indexing_status,
        indexing_error=document.indexing_error,
        uploaded_at=document.uploaded_at,
        processed_at=document.processed_at,
        indexed_at=document.indexed_at,
        extraction_metadata=_metadata(document),
    )


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    deal_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    deal = db.get(Deal, deal_id)
    if not deal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")

    try:
        stored_path, stored_name, file_size, file_type = save_upload(file, deal_id)
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    document = Document(
        deal_id=deal_id,
        filename=stored_name,
        original_filename=file.filename or stored_name,
        file_type=file_type,
        file_size=file_size,
        file_path=str(stored_path),
        processing_status="processing",
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        extracted_text, extraction_metadata = process_document(stored_path, file_type)
        document.extracted_text = extracted_text
        document.extraction_metadata = extraction_metadata
        document.processing_status = "completed"
        document.error_message = None
    except DocumentProcessingError as exc:
        document.processing_status = "failed"
        document.error_message = str(exc)
    except Exception:
        document.processing_status = "failed"
        document.error_message = "Unexpected processing failure."
    finally:
        document.processed_at = datetime.utcnow()
        db.commit()
        db.refresh(document)

    message = (
        "Document uploaded and processed."
        if document.processing_status == "completed"
        else "Document uploaded but processing failed."
    )
    return DocumentUploadResponse(document=_response(document), message=message)


@router.get("/deal/{deal_id}", response_model=DocumentListResponse)
def list_deal_documents(deal_id: int, db: Session = Depends(get_db)) -> DocumentListResponse:
    if not db.get(Deal, deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")

    documents = db.scalars(
        select(Document).where(Document.deal_id == deal_id).order_by(Document.uploaded_at.desc())
    ).all()
    return DocumentListResponse(items=[_response(document) for document in documents], total=len(documents))


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(document_id: int, db: Session = Depends(get_db)) -> DocumentDetailResponse:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    preview = document.extracted_text[:PREVIEW_LENGTH] if document.extracted_text else None
    return DocumentDetailResponse(
        **_response(document).model_dump(),
        extracted_text_preview=preview,
        preview_truncated=bool(document.extracted_text and len(document.extracted_text) > PREVIEW_LENGTH),
    )


@router.delete("/{document_id}", response_model=DeleteDocumentResponse)
def delete_document(document_id: int, db: Session = Depends(get_db)) -> DeleteDocumentResponse:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    deletion_warning = None
    try:
        VectorStore().delete_document(document.id)
    except VectorStoreError as exc:
        logger.warning("Failed to delete vectors for document %s: %s", document.id, exc)

    try:
        deleted_file = delete_stored_file(document.file_path)
        if not deleted_file:
            deletion_warning = " Stored file was already missing."
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to delete stored file.") from exc

    db.delete(document)
    db.commit()
    return DeleteDocumentResponse(success=True, message=f"Document deleted.{deletion_warning or ''}")


@router.post("/{document_id}/index", response_model=DocumentIndexResponse)
def index_document(document_id: int, db: Session = Depends(get_db)) -> DocumentIndexResponse:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    try:
        chunk_count = DocumentIndexingService().index_document(db, document)
        db.refresh(document)
    except DocumentIndexingError as exc:
        db.refresh(document)
        if isinstance(exc.__cause__, (OllamaError, VectorStoreError)):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return DocumentIndexResponse(
        document_id=document.id,
        indexing_status=document.indexing_status,
        indexed_at=document.indexed_at,
        indexing_error=document.indexing_error,
        chunk_count=chunk_count,
        message=f"Indexed {chunk_count} chunks.",
    )


@router.get("/{document_id}/index-status", response_model=DocumentIndexStatusResponse)
def document_index_status(document_id: int, db: Session = Depends(get_db)) -> DocumentIndexStatusResponse:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return DocumentIndexStatusResponse(
        document_id=document.id,
        indexing_status=document.indexing_status,
        indexed_at=document.indexed_at,
        indexing_error=document.indexing_error,
    )


@router.get("/{document_id}/download")
def download_document(document_id: int, db: Session = Depends(get_db)) -> FileResponse:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    try:
        path = ensure_inside_upload_dir(Path(document.file_path))
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")

    return FileResponse(path=path, filename=document.original_filename, media_type="application/octet-stream")
