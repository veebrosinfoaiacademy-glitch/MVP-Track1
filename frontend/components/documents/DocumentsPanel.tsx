"use client";

import { useState } from "react";

import { DocumentList } from "@/components/documents/DocumentList";
import { DocumentUpload } from "@/components/documents/DocumentUpload";
import { indexDealDocuments } from "@/lib/api";
import type { DealDocument } from "@/types/document";

export function DocumentsPanel({ dealId, initialDocuments }: { dealId: number; initialDocuments: DealDocument[] }) {
  const [documents, setDocuments] = useState(initialDocuments);
  const [isIndexingAll, setIsIndexingAll] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function patchDocument(documentId: number, patch: Partial<DealDocument>) {
    setDocuments((current) => current.map((document) => (document.id === documentId ? { ...document, ...patch } : document)));
  }

  async function runIndexAll() {
    setIsIndexingAll(true);
    setMessage(null);
    setError(null);
    try {
      const results = await indexDealDocuments(dealId);
      for (const result of results) {
        patchDocument(result.document_id, {
          indexing_status: result.indexing_status,
          indexed_at: result.indexed_at,
          indexing_error: result.indexing_error
        });
      }
      const indexed = results.filter((result) => result.indexing_status === "indexed").length;
      setMessage(`Indexed ${indexed} of ${results.length} documents.`);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to index documents.");
    } finally {
      setIsIndexingAll(false);
    }
  }

  return (
    <div className="grid gap-5">
      <div className="flex flex-col gap-3 rounded-lg border border-line bg-white p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h3 className="text-sm font-semibold text-ink">Document Indexing</h3>
          <p className="mt-1 text-sm text-slate-500">Index completed documents before using the AI Assistant.</p>
          {message && <p className="mt-2 text-sm text-success">{message}</p>}
          {error && <p className="mt-2 text-sm text-danger">{error}</p>}
        </div>
        <button
          className="rounded-md bg-signal px-3 py-2 text-sm font-semibold text-white disabled:opacity-50"
          disabled={isIndexingAll || !documents.some((document) => document.processing_status === "completed")}
          onClick={runIndexAll}
        >
          {isIndexingAll ? "Indexing..." : "Index All Documents"}
        </button>
      </div>
      <DocumentUpload
        dealId={dealId}
        onUploaded={(document) => setDocuments((current) => [document, ...current.filter((item) => item.id !== document.id)])}
      />
      <DocumentList
        documents={documents}
        onDeleted={(documentId) => setDocuments((current) => current.filter((document) => document.id !== documentId))}
        onIndexed={patchDocument}
      />
    </div>
  );
}
