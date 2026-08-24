import type { IndexingStatus, ProcessingStatus } from "@/types/document";

const styles: Record<ProcessingStatus, string> = {
  uploaded: "bg-slate-100 text-slate-700 ring-slate-200",
  processing: "bg-blue-50 text-signal ring-blue-200",
  completed: "bg-emerald-50 text-success ring-emerald-200",
  failed: "bg-red-50 text-danger ring-red-200"
};

export function DocumentStatus({ status }: { status: ProcessingStatus }) {
  return (
    <span className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold capitalize ring-1 ${styles[status]}`}>
      {status}
    </span>
  );
}

const indexingStyles: Record<IndexingStatus, string> = {
  not_indexed: "bg-slate-100 text-slate-700 ring-slate-200",
  indexing: "bg-blue-50 text-signal ring-blue-200",
  indexed: "bg-emerald-50 text-success ring-emerald-200",
  failed: "bg-red-50 text-danger ring-red-200"
};

const indexingLabels: Record<IndexingStatus, string> = {
  not_indexed: "Not Indexed",
  indexing: "Indexing",
  indexed: "Indexed",
  failed: "Index Failed"
};

export function IndexingStatusBadge({ status }: { status: IndexingStatus }) {
  return (
    <span className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ring-1 ${indexingStyles[status]}`}>
      {indexingLabels[status]}
    </span>
  );
}
