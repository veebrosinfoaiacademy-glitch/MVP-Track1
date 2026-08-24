from __future__ import annotations

import os
from pathlib import Path

from app.config import get_settings, is_production


class StorageError(RuntimeError):
    pass


class LocalStorageService:
    provider = "local"

    def __init__(self) -> None:
        settings = get_settings()
        if settings.storage_provider != "local":
            raise StorageError(f"Unsupported storage provider '{settings.storage_provider}'.")
        self.root = settings.upload_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def ensure_inside_root(self, path: Path) -> Path:
        upload_root = self.root.resolve()
        resolved = path.resolve()
        if os.path.commonpath([upload_root, resolved]) != str(upload_root):
            raise StorageError("Invalid storage path.")
        return resolved

    def directory(self, *parts: str | int) -> Path:
        directory = self.ensure_inside_root(self.root.joinpath(*(str(part) for part in parts)))
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def delete_file(self, path: str | Path) -> bool:
        target = self.ensure_inside_root(Path(path))
        if not target.exists():
            return False
        if not target.is_file():
            raise StorageError("Stored path is not a file.")
        target.unlink()
        return True

    def status(self) -> str:
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            probe = self.ensure_inside_root(self.root / ".storage_probe")
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return "available"
        except Exception:
            return "unavailable"

    def production_warning(self) -> str | None:
        if is_production() and get_settings().storage_provider == "local":
            return "Local storage is configured in production. Use a Render persistent disk for durable files."
        return None


def get_storage_service() -> LocalStorageService:
    return LocalStorageService()
