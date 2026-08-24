from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.document import Document
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStore


class DocumentIndexingError(RuntimeError):
    pass


class DocumentIndexingService:
    def __init__(
        self,
        chunker: ChunkingService | None = None,
        embeddings: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
    ) -> None:
        self.chunker = chunker or ChunkingService()
        self.embeddings = embeddings or EmbeddingService()
        self.vector_store = vector_store or VectorStore()

    def index_document(self, db: Session, document: Document) -> int:
        if document.processing_status != "completed":
            raise DocumentIndexingError("Document must be successfully processed before indexing.")
        if not document.extracted_text or not document.extracted_text.strip():
            raise DocumentIndexingError("Document contains no extractable text to index.")

        document.indexing_status = "indexing"
        document.indexing_error = None
        db.commit()

        try:
            chunks = self.chunker.chunk_text(document.extracted_text)
            if not chunks:
                raise DocumentIndexingError("Document did not produce any non-empty chunks.")

            self.vector_store.delete_document(document.id)
            texts = [chunk.text for chunk in chunks]
            vectors = self.embeddings.embed_batch(texts)
            ids = [f"document-{document.id}-chunk-{chunk.chunk_index}" for chunk in chunks]
            metadatas = [
                {
                    "deal_id": document.deal_id,
                    "document_id": document.id,
                    "filename": document.original_filename,
                    "file_type": document.file_type,
                    "chunk_index": chunk.chunk_index,
                }
                for chunk in chunks
            ]
            self.vector_store.add_chunks(ids=ids, texts=texts, embeddings=vectors, metadatas=metadatas)
        except Exception as exc:
            document.indexing_status = "failed"
            document.indexing_error = str(exc)
            document.indexed_at = None
            db.commit()
            raise DocumentIndexingError(str(exc)) from exc

        document.indexing_status = "indexed"
        document.indexing_error = None
        document.indexed_at = datetime.utcnow()
        db.commit()
        return len(chunks)
