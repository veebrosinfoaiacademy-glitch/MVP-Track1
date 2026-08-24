"use client";

import type { DocumentDetail } from "@/types/document";

export function DocumentPreview({ document, onClose }: { document: DocumentDetail; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4">
      <div className="max-h-[90vh] w-full max-w-3xl overflow-hidden rounded-lg bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <div>
            <h3 className="text-base font-semibold text-ink">{document.original_filename}</h3>
            <p className="text-sm text-slate-500">
              {document.file_type.toUpperCase()} · {document.processing_status}
            </p>
          </div>
          <button className="rounded-md border border-line px-3 py-2 text-sm font-medium" onClick={onClose}>
            Close
          </button>
        </div>
        <div className="grid gap-4 overflow-y-auto p-5">
          <dl className="grid gap-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="font-medium text-slate-500">File Size</dt>
              <dd className="text-ink">{(document.file_size / 1024).toFixed(1)} KB</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-500">Uploaded</dt>
              <dd className="text-ink">{new Date(document.uploaded_at).toLocaleString()}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-500">Processed</dt>
              <dd className="text-ink">{document.processed_at ? new Date(document.processed_at).toLocaleString() : "Pending"}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-500">Extraction</dt>
              <dd className="text-ink">{metadataSummary(document.extraction_metadata)}</dd>
            </div>
          </dl>
          {document.error_message && (
            <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-danger">{document.error_message}</div>
          )}
          <div>
            <h4 className="mb-2 text-sm font-semibold text-ink">Extracted Text Preview</h4>
            <pre className="max-h-80 overflow-auto rounded-md border border-line bg-slate-50 p-3 text-xs leading-5 text-slate-700">
              {document.extracted_text_preview || "No preview available."}
            </pre>
            {document.preview_truncated && <p className="mt-2 text-xs text-slate-500">Preview truncated to keep the response lightweight.</p>}
          </div>
        </div>
      </div>
    </div>
  );
}

function metadataSummary(metadata?: Record<string, unknown> | null) {
  if (!metadata) return "Not available";
  if (typeof metadata.extracted_characters === "number") return `${metadata.extracted_characters.toLocaleString()} characters`;
  if (typeof metadata.row_count === "number") return `${metadata.row_count.toLocaleString()} rows`;
  if (typeof metadata.sheet_count === "number") return `${metadata.sheet_count.toLocaleString()} sheets`;
  return "Available";
}
