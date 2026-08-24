from __future__ import annotations

import os
import re
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.config import allowed_extensions, get_settings
from app.services.storage_service import StorageError, get_storage_service


class FileValidationError(ValueError):
    pass


def _safe_name(filename: str) -> str:
    stem = Path(filename).stem or "document"
    suffix = Path(filename).suffix.lower()
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip(".-") or "document"
    return f"{safe_stem[:80]}-{uuid4().hex}{suffix}"


def extension_for(filename: str) -> str:
    extension = Path(filename).suffix.lower().lstrip(".")
    if not extension:
        raise FileValidationError("File must have an extension.")
    if extension not in allowed_extensions():
        allowed = ", ".join(sorted(allowed_extensions()))
        raise FileValidationError(f"Unsupported file type '.{extension}'. Allowed types: {allowed}.")
    return extension


def deal_upload_dir(deal_id: int) -> Path:
    return get_storage_service().directory("deals", deal_id)


def ensure_inside_upload_dir(path: Path) -> Path:
    try:
        return get_storage_service().ensure_inside_root(path)
    except StorageError as exc:
        raise FileValidationError(str(exc)) from exc


def save_upload(file: UploadFile, deal_id: int) -> tuple[Path, str, int, str]:
    original_name = Path(file.filename or "").name
    extension = extension_for(original_name)
    stored_name = _safe_name(original_name)
    destination = ensure_inside_upload_dir(deal_upload_dir(deal_id) / stored_name)
    max_bytes = get_settings().max_upload_size_mb * 1024 * 1024
    total = 0

    with destination.open("wb") as handle:
        while chunk := file.file.read(1024 * 1024):
            total += len(chunk)
            if total > max_bytes:
                handle.close()
                destination.unlink(missing_ok=True)
                raise FileValidationError(
                    f"File is too large. Maximum size is {get_settings().max_upload_size_mb} MB."
                )
            handle.write(chunk)

    if total == 0:
        destination.unlink(missing_ok=True)
        raise FileValidationError("Uploaded file is empty.")

    return destination, stored_name, total, extension


def delete_stored_file(path: str) -> bool:
    try:
        return get_storage_service().delete_file(path)
    except StorageError as exc:
        raise FileValidationError(str(exc)) from exc
