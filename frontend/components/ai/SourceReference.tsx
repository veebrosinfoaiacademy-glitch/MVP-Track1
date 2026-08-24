"use client";

import type { ChatSource } from "@/types/chat";

export function SourceReference({
  source,
  onOpen
}: {
  source: ChatSource;
  onOpen: (documentId: number) => void;
}) {
  return (
    <div className="rounded-md border border-line bg-slate-50 p-3">
      <button className="text-sm font-semibold text-signal hover:underline" onClick={() => onOpen(source.document_id)}>
        {source.filename}
      </button>
      <p className="mt-1 text-xs text-slate-500">Chunk {source.chunk_index}</p>
      <p className="mt-2 text-sm leading-6 text-slate-700">{source.excerpt}</p>
    </div>
  );
}
