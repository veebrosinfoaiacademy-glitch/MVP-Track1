from __future__ import annotations

import json
import math
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.document import Document
from app.models.financial_dataset import FinancialDataset
from app.services.storage_service import StorageError, get_storage_service

SUPPORTED_FINANCIAL_EXTENSIONS = {"csv", "xlsx"}


class FinancialDataError(ValueError):
    pass


class FinancialDataService:
    def _safe_name(self, filename: str) -> str:
        stem = Path(filename).stem or "financial"
        suffix = Path(filename).suffix.lower()
        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip(".-") or "financial"
        return f"{safe_stem[:80]}-{uuid4().hex}{suffix}"

    def _extension(self, filename: str) -> str:
        extension = Path(filename).suffix.lower().lstrip(".")
        if extension not in SUPPORTED_FINANCIAL_EXTENSIONS:
            raise FinancialDataError("Financial datasets must be CSV or XLSX files.")
        return extension

    def _financial_dir(self, deal_id: int) -> Path:
        return get_storage_service().directory("deals", deal_id, "financial")

    def _ensure_inside_upload_dir(self, path: Path) -> Path:
        try:
            return get_storage_service().ensure_inside_root(path)
        except StorageError as exc:
            raise FinancialDataError(str(exc)) from exc

    def save_upload(self, file: UploadFile, deal_id: int) -> tuple[Path, str, int, str]:
        original_name = Path(file.filename or "").name
        extension = self._extension(original_name)
        stored_name = self._safe_name(original_name)
        destination = self._ensure_inside_upload_dir(self._financial_dir(deal_id) / stored_name)
        max_bytes = get_settings().max_financial_upload_size_mb * 1024 * 1024
        total = 0
        with destination.open("wb") as handle:
            while chunk := file.file.read(1024 * 1024):
                total += len(chunk)
                if total > max_bytes:
                    handle.close()
                    destination.unlink(missing_ok=True)
                    raise FinancialDataError(
                        f"File is too large. Maximum size is {get_settings().max_financial_upload_size_mb} MB."
                    )
                handle.write(chunk)
        if total == 0:
            destination.unlink(missing_ok=True)
            raise FinancialDataError("Uploaded financial file is empty.")
        return destination, stored_name, total, extension

    def create_from_upload(self, db: Session, deal_id: int, file: UploadFile) -> FinancialDataset:
        path, stored_name, _size, file_type = self.save_upload(file, deal_id)
        return self._create_dataset(
            db=db,
            deal_id=deal_id,
            document_id=None,
            filename=stored_name,
            original_filename=file.filename or stored_name,
            file_path=str(path),
            file_type=file_type,
        )

    def create_from_document(self, db: Session, document: Document) -> FinancialDataset:
        file_type = self._extension(document.original_filename)
        return self._create_dataset(
            db=db,
            deal_id=document.deal_id,
            document_id=document.id,
            filename=document.filename,
            original_filename=document.original_filename,
            file_path=document.file_path,
            file_type=file_type,
        )

    def _create_dataset(
        self,
        db: Session,
        deal_id: int,
        document_id: int | None,
        filename: str,
        original_filename: str,
        file_path: str,
        file_type: str,
    ) -> FinancialDataset:
        dataset = FinancialDataset(
            deal_id=deal_id,
            document_id=document_id,
            filename=filename,
            original_filename=original_filename,
            file_path=file_path,
            file_type=file_type,
            processing_status="processing",
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        try:
            metadata = self.inspect_file(Path(file_path), file_type)
            dataset.row_count = metadata["row_count"]
            dataset.sheet_count = metadata["sheet_count"]
            dataset.column_metadata = json.dumps(metadata["column_metadata"])
            dataset.processing_status = "completed"
            dataset.error_message = None
        except Exception as exc:
            dataset.processing_status = "failed"
            dataset.error_message = str(exc)
        dataset.processed_at = datetime.utcnow()
        dataset.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(dataset)
        return dataset

    def inspect_file(self, path: Path, file_type: str) -> dict:
        if not path.exists():
            raise FinancialDataError("Dataset file is unavailable.")
        if file_type == "csv":
            df = pd.read_csv(path)
            return {
                "row_count": len(df),
                "sheet_count": 0,
                "column_metadata": {"columns": self._columns(df), "sheets": []},
            }
        if file_type == "xlsx":
            sheets = pd.read_excel(path, sheet_name=None, engine="openpyxl")
            sheet_metadata = []
            total_rows = 0
            for sheet_name, df in sheets.items():
                total_rows += len(df)
                sheet_metadata.append({"sheet_name": sheet_name, "row_count": len(df), "columns": self._columns(df)})
            first_columns = sheet_metadata[0]["columns"] if sheet_metadata else []
            return {
                "row_count": total_rows,
                "sheet_count": len(sheet_metadata),
                "column_metadata": {"columns": first_columns, "sheets": sheet_metadata},
            }
        raise FinancialDataError("Unsupported financial file type.")

    def read_dataframe(self, dataset: FinancialDataset, sheet_name: str | None = None) -> pd.DataFrame:
        path = Path(dataset.file_path)
        if not path.exists():
            raise FinancialDataError("Dataset file is unavailable.")
        if dataset.file_type == "csv":
            return pd.read_csv(path)
        if dataset.file_type == "xlsx":
            return pd.read_excel(path, sheet_name=sheet_name or 0, engine="openpyxl")
        raise FinancialDataError("Unsupported financial file type.")

    def delete_dataset_file_if_owned(self, dataset: FinancialDataset) -> None:
        if dataset.document_id:
            return
        path = self._ensure_inside_upload_dir(Path(dataset.file_path))
        try:
            get_storage_service().delete_file(path)
        except StorageError as exc:
            raise FinancialDataError(str(exc)) from exc

    def _columns(self, df: pd.DataFrame) -> list[dict]:
        return [{"name": str(column), "dtype": str(dtype)} for column, dtype in df.dtypes.items()]


def json_safe(value):
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if hasattr(value, "item"):
        return json_safe(value.item())
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value
