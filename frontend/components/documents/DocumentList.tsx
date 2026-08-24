"use client";

import { useState } from "react";
import { Download, Eye, Trash2 } from "lucide-react";

import { analyzeDocumentRisks, createFinancialDatasetFromDocument, deleteDocument, documentDownloadUrl, getDocument, indexDocument } from "@/lib/api";
import type { DealDocument, DocumentDetail } from "@/types/document";
import { DocumentPreview } from "@/components/documents/DocumentPreview";
import { DocumentStatus, IndexingStatusBadge } from "@/components/documents/DocumentStatus";

export function DocumentList({
  documents,
  onDeleted,
  onIndexed
}: {
  documents: DealDocument[];
  onDeleted: (documentId: number) => void;
  onIndexed: (documentId: number, patch: Partial<DealDocument>) => void;
}) {
  const [preview, setPreview] = useState<DocumentDetail | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function openPreview(documentId: number) {
    setError(null);
    setNotice(null);
    setBusyId(documentId);
    try {
      setPreview(await getDocument(documentId));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to load document details.");
    } finally {
      setBusyId(null);
    }
  }

  async function removeDocument(documentId: number) {
    if (!window.confirm("Delete this document?")) return;
    setError(null);
    setNotice(null);
    setBusyId(documentId);
    try {
      await deleteDocument(documentId);
      onDeleted(documentId);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to delete document.");
    } finally {
      setBusyId(null);
    }
  }

  async function runIndex(document: DealDocument) {
    setError(null);
    setNotice(null);
    setBusyId(document.id);
    onIndexed(document.id, { indexing_status: "indexing", indexing_error: null });
    try {
      const result = await indexDocument(document.id);
      onIndexed(document.id, {
        indexing_status: result.indexing_status,
        indexed_at: result.indexed_at,
        indexing_error: result.indexing_error
      });
    } catch (exc) {
      const message = exc instanceof Error ? exc.message : "Unable to index document.";
      setError(message);
      onIndexed(document.id, { indexing_status: "failed", indexing_error: message });
    } finally {
      setBusyId(null);
    }
  }

  async function analyzeRisks(document: DealDocument) {
    setError(null);
    setNotice(null);
    setBusyId(document.id);
    try {
      const result = await analyzeDocumentRisks(document.id);
      setNotice(`Risk analysis completed. Created ${result.risks_created}, skipped ${result.risks_skipped}.`);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to analyze document risks.");
    } finally {
      setBusyId(null);
    }
  }

  async function useForFinancials(document: DealDocument) {
    setError(null);
    setNotice(null);
    setBusyId(document.id);
    try {
      const dataset = await createFinancialDatasetFromDocument(document.id);
      setNotice(`Created financial dataset from ${dataset.original_filename}.`);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to create financial dataset from document.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="rounded-lg border border-line bg-white">
      <div className="border-b border-line px-4 py-3">
        <h3 className="text-sm font-semibold text-ink">Documents</h3>
        {notice && <p className="mt-2 text-sm text-success">{notice}</p>}
        {error && <p className="mt-2 text-sm text-danger">{error}</p>}
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-line text-sm">
          <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
            <tr>
              <th className="px-4 py-3">File</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Size</th>
              <th className="px-4 py-3">Uploaded</th>
              <th className="px-4 py-3">Processing</th>
              <th className="px-4 py-3">Indexing</th>
              <th className="px-4 py-3">Extraction</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {documents.map((document) => (
              <tr key={document.id}>
                <td className="max-w-80 px-4 py-4 font-medium text-ink">{document.original_filename}</td>
                <td className="px-4 py-4 uppercase text-slate-600">{document.file_type}</td>
                <td className="px-4 py-4 text-slate-600">{(document.file_size / 1024).toFixed(1)} KB</td>
                <td className="px-4 py-4 text-slate-600">{new Date(document.uploaded_at).toLocaleDateString()}</td>
                <td className="px-4 py-4"><DocumentStatus status={document.processing_status} /></td>
                <td className="px-4 py-4">
                  <div className="grid gap-1">
                    <IndexingStatusBadge status={document.indexing_status} />
                    {document.indexing_error && <span className="max-w-52 text-xs text-danger">{document.indexing_error}</span>}
                  </div>
                </td>
                <td className="max-w-72 px-4 py-4 text-slate-600">{extractionText(document)}</td>
                <td className="px-4 py-4">
                  <div className="flex flex-wrap gap-2">
                    <button
                      className="rounded-md border border-line px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                      disabled={
                        busyId === document.id ||
                        document.processing_status !== "completed" ||
                        document.indexing_status === "indexing"
                      }
                      onClick={() => runIndex(document)}
                    >
                      {document.indexing_status === "indexed" ? "Re-index" : "Index"}
                    </button>
                    <button
                      className="rounded-md border border-line px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                      disabled={busyId === document.id || document.processing_status !== "completed"}
                      onClick={() => analyzeRisks(document)}
                    >
                      Analyze Risks
                    </button>
                    {(document.file_type === "csv" || document.file_type === "xlsx") && (
                      <button
                        className="rounded-md border border-line px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                        disabled={busyId === document.id || document.processing_status !== "completed"}
                        onClick={() => useForFinancials(document)}
                      >
                        Use for Financials
                      </button>
                    )}
                    <button
                      className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-line text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                      disabled={busyId === document.id}
                      onClick={() => openPreview(document.id)}
                      title="View details"
                    >
                      <Eye className="h-4 w-4" />
                    </button>
                    <a
                      className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-line text-slate-600 hover:bg-slate-50"
                      href={documentDownloadUrl(document.id)}
                      title="Download"
                    >
                      <Download className="h-4 w-4" />
                    </a>
                    <button
                      className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-line text-danger hover:bg-red-50 disabled:opacity-50"
                      disabled={busyId === document.id}
                      onClick={() => removeDocument(document.id)}
                      title="Delete"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
            {!documents.length && (
              <tr>
                <td className="px-4 py-10 text-center text-slate-500" colSpan={8}>
                  No documents uploaded for this deal yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {preview && <DocumentPreview document={preview} onClose={() => setPreview(null)} />}
    </div>
  );
}

function extractionText(document: DealDocument) {
  if (document.error_message) return document.error_message;
  const metadata = document.extraction_metadata;
  if (!metadata) return "Pending";
  if (typeof metadata.extracted_characters === "number") return `${metadata.extracted_characters.toLocaleString()} characters`;
  if (typeof metadata.row_count === "number") return `${metadata.row_count.toLocaleString()} rows`;
  if (typeof metadata.sheet_count === "number") return `${metadata.sheet_count.toLocaleString()} sheets`;
  return "Processed";
}
