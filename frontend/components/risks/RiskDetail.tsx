"use client";

import { DocumentPreview } from "@/components/documents/DocumentPreview";
import { RiskSeverityBadge } from "@/components/risks/RiskSeverityBadge";
import { getDocument } from "@/lib/api";
import type { DocumentDetail } from "@/types/document";
import type { Risk } from "@/types/risk";
import { useState } from "react";

export function RiskDetail({ risk, onClose }: { risk: Risk; onClose: () => void }) {
  const [preview, setPreview] = useState<DocumentDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function openDocument() {
    if (!risk.document_id) return;
    setError(null);
    try {
      setPreview(await getDocument(risk.document_id));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to open source document.");
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4">
      <div className="max-h-[90vh] w-full max-w-3xl overflow-hidden rounded-lg bg-white shadow-xl">
        <div className="flex items-start justify-between border-b border-line px-5 py-4">
          <div>
            <div className="mb-2 flex flex-wrap gap-2">
              <RiskSeverityBadge severity={risk.severity} />
              <span className="rounded-full bg-blue-50 px-2 py-1 text-xs font-semibold text-signal ring-1 ring-blue-200">{risk.category}</span>
              <span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-semibold text-slate-700 ring-1 ring-slate-200">{risk.status}</span>
            </div>
            <h3 className="text-lg font-semibold text-ink">{risk.title}</h3>
          </div>
          <button className="rounded-md border border-line px-3 py-2 text-sm font-medium" onClick={onClose}>
            Close
          </button>
        </div>
        <div className="grid gap-4 overflow-y-auto p-5 text-sm">
          {error && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-danger">{error}</div>}
          <section>
            <h4 className="font-semibold text-ink">Description</h4>
            <p className="mt-2 leading-6 text-slate-700">{risk.description}</p>
          </section>
          <section>
            <h4 className="font-semibold text-ink">Source Document</h4>
            {risk.document_id ? (
              <button className="mt-2 text-signal hover:underline" onClick={openDocument}>
                {risk.document_filename ?? `Document ${risk.document_id}`}
              </button>
            ) : (
              <p className="mt-2 text-slate-600">No source document linked.</p>
            )}
          </section>
          <section>
            <h4 className="font-semibold text-ink">Source Text</h4>
            <pre className="mt-2 whitespace-pre-wrap rounded-md border border-line bg-slate-50 p-3 text-xs leading-5 text-slate-700">{risk.source_text}</pre>
          </section>
          <dl className="grid gap-3 sm:grid-cols-2">
            <div>
              <dt className="font-medium text-slate-500">Source Reference</dt>
              <dd className="text-ink">{risk.source_reference ?? "Not available"}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-500">Confidence</dt>
              <dd className="text-ink">{risk.analysis_confidence ? Number(risk.analysis_confidence).toFixed(2) : "Not provided"}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-500">Created</dt>
              <dd className="text-ink">{new Date(risk.created_at).toLocaleString()}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-500">Updated</dt>
              <dd className="text-ink">{new Date(risk.updated_at).toLocaleString()}</dd>
            </div>
          </dl>
        </div>
      </div>
      {preview && <DocumentPreview document={preview} onClose={() => setPreview(null)} />}
    </div>
  );
}
