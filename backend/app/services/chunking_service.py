from __future__ import annotations

from dataclasses import dataclass

from app.config import get_settings


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    text: str


class ChunkingService:
    def __init__(self, chunk_size: int | None = None, chunk_overlap: int | None = None) -> None:
        settings = get_settings()
        self.chunk_size = max(200, chunk_size or settings.chunk_size)
        self.chunk_overlap = max(0, min(chunk_overlap if chunk_overlap is not None else settings.chunk_overlap, self.chunk_size // 2))

    def chunk_text(self, text: str) -> list[TextChunk]:
        clean = "\n\n".join(part.strip() for part in text.split("\n\n") if part.strip())
        if not clean:
            return []

        chunks: list[str] = []
        current = ""
        for paragraph in clean.split("\n\n"):
            candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
            if len(candidate) <= self.chunk_size:
                current = candidate
                continue
            if current:
                chunks.extend(self._split_long_text(current))
            current = paragraph
        if current:
            chunks.extend(self._split_long_text(current))

        return [TextChunk(index, chunk) for index, chunk in enumerate(chunk for chunk in chunks if chunk.strip())]

    def _split_long_text(self, text: str) -> list[str]:
        if len(text) <= self.chunk_size:
            return [text]

        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            if end < len(text):
                boundary = max(text.rfind(". ", start, end), text.rfind("\n", start, end), text.rfind(" ", start, end))
                if boundary > start + self.chunk_size // 2:
                    end = boundary + 1
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end >= len(text):
                break
            start = max(end - self.chunk_overlap, start + 1)
        return chunks
