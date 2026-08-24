from __future__ import annotations

from dataclasses import dataclass
import logging
import os

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings


class VectorStoreError(RuntimeError):
    pass


@dataclass(frozen=True)
class SearchResult:
    document_id: int
    filename: str
    chunk_index: int
    text: str
    distance: float | None


class VectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(settings.chroma_persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(name=settings.chroma_collection_name)

    def add_chunks(self, ids: list[str], texts: list[str], embeddings: list[list[float]], metadatas: list[dict]) -> None:
        if not ids:
            return
        try:
            self.collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)
        except Exception as exc:
            raise VectorStoreError("Failed to add document chunks to ChromaDB.") from exc

    def delete_document(self, document_id: int) -> None:
        try:
            self.collection.delete(where={"document_id": document_id})
        except Exception as exc:
            raise VectorStoreError("Failed to delete document vectors from ChromaDB.") from exc

    def delete_deal(self, deal_id: int) -> None:
        try:
            self.collection.delete(where={"deal_id": deal_id})
        except Exception as exc:
            raise VectorStoreError("Failed to delete deal vectors from ChromaDB.") from exc

    def search(self, deal_id: int, query_embedding: list[float], top_k: int) -> list[SearchResult]:
        try:
            result = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where={"deal_id": deal_id},
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            raise VectorStoreError("Failed to search ChromaDB.") from exc

        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        seen: set[tuple[int, int]] = set()
        results: list[SearchResult] = []
        for text, metadata, distance in zip(documents, metadatas, distances):
            document_id = int(metadata.get("document_id"))
            chunk_index = int(metadata.get("chunk_index"))
            key = (document_id, chunk_index)
            if key in seen:
                continue
            seen.add(key)
            results.append(
                SearchResult(
                    document_id=document_id,
                    filename=str(metadata.get("filename", "Document")),
                    chunk_index=chunk_index,
                    text=text,
                    distance=float(distance) if distance is not None else None,
                )
            )
        return results

    def status(self) -> str:
        try:
            self.collection.count()
            return "available"
        except Exception:
            return "unavailable"
