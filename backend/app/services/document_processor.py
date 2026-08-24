from __future__ import annotations

import json
from pathlib import Path

import fitz
import pandas as pd
from docx import Document as DocxDocument


MAX_TEXT_CHARS = 200_000
MAX_TABLE_ROWS = 50
MAX_CELL_CHARS = 240


class DocumentProcessingError(RuntimeError):
    pass


def _limited_text(text: str) -> tuple[str, bool]:
    clean = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if len(clean) <= MAX_TEXT_CHARS:
        return clean, False
    return clean[:MAX_TEXT_CHARS], True


def extract_pdf_text(path: Path) -> tuple[str, dict]:
    try:
        pdf = fitz.open(path)
    except Exception as exc:
        raise DocumentProcessingError("Unable to read PDF file.") from exc

    parts: list[str] = []
    try:
        for index, page in enumerate(pdf, start=1):
            page_text = page.get_text("text").strip()
            if page_text:
                parts.append(f"Page {index}\n{page_text}")
        text, truncated = _limited_text("\n\n".join(parts))
        metadata = {
            "page_count": pdf.page_count,
            "extracted_characters": len(text),
            "truncated": truncated,
            "warning": None if text else "No extractable text was found. OCR is not implemented in Phase 2.",
        }
        return text, metadata
    finally:
        pdf.close()


def extract_docx_text(path: Path) -> tuple[str, dict]:
    try:
        document = DocxDocument(path)
    except Exception as exc:
        raise DocumentProcessingError("Unable to read DOCX file.") from exc

    parts: list[str] = []
    parts.extend(paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip())

    for table_index, table in enumerate(document.tables, start=1):
        parts.append(f"Table {table_index}")
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))

    text, truncated = _limited_text("\n".join(parts))
    return text, {
        "paragraph_count": len(document.paragraphs),
        "table_count": len(document.tables),
        "extracted_characters": len(text),
        "truncated": truncated,
    }


def _clean_cell(value: object) -> str:
    if pd.isna(value):
        return ""
    clean = " ".join(str(value).split())
    if len(clean) <= MAX_CELL_CHARS:
        return clean
    return f"{clean[:MAX_CELL_CHARS].rstrip()}..."


def _dataframe_summary(df: pd.DataFrame, label: str) -> str:
    preview_rows = []
    for index, row in df.head(MAX_TABLE_ROWS).iterrows():
        cells = [f"{column}={_clean_cell(row[column])}" for column in df.columns]
        preview_rows.append(f"Row {index + 1}: " + "; ".join(cells))

    return (
        f"{label}\n"
        f"Rows: {len(df)}\n"
        f"Columns: {', '.join(str(column) for column in df.columns)}\n"
        f"Preview first {min(len(df), MAX_TABLE_ROWS)} rows:\n" + "\n".join(preview_rows)
    )


def extract_csv_text(path: Path) -> tuple[str, dict]:
    try:
        df = pd.read_csv(path)
    except Exception as exc:
        raise DocumentProcessingError("Unable to read CSV file.") from exc

    text, truncated = _limited_text(_dataframe_summary(df, "CSV Dataset"))
    return text, {
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": [str(column) for column in df.columns],
        "preview_rows": min(len(df), MAX_TABLE_ROWS),
        "extracted_characters": len(text),
        "truncated": truncated,
    }


def extract_xlsx_text(path: Path) -> tuple[str, dict]:
    try:
        sheets = pd.read_excel(path, sheet_name=None, engine="openpyxl")
    except Exception as exc:
        raise DocumentProcessingError("Unable to read XLSX file.") from exc

    parts: list[str] = []
    sheet_metadata: list[dict] = []
    for sheet_name, df in sheets.items():
        parts.append(_dataframe_summary(df, f"Sheet: {sheet_name}"))
        sheet_metadata.append(
            {
                "sheet_name": sheet_name,
                "row_count": len(df),
                "column_count": len(df.columns),
                "columns": [str(column) for column in df.columns],
            }
        )

    text, truncated = _limited_text("\n\n".join(parts))
    return text, {
        "sheet_count": len(sheets),
        "sheets": sheet_metadata,
        "preview_rows_per_sheet": MAX_TABLE_ROWS,
        "extracted_characters": len(text),
        "truncated": truncated,
    }


def process_document(path: Path, file_type: str) -> tuple[str, str]:
    processors = {
        "pdf": extract_pdf_text,
        "docx": extract_docx_text,
        "csv": extract_csv_text,
        "xlsx": extract_xlsx_text,
    }
    processor = processors.get(file_type)
    if not processor:
        raise DocumentProcessingError(f"Unsupported file type '{file_type}'.")
    extracted_text, metadata = processor(path)
    return extracted_text, json.dumps(metadata)
