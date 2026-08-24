"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { AiAssistant } from "@/components/ai/AiAssistant";
import { DealOverview } from "@/components/deal/DealOverview";
import { DocumentsPanel } from "@/components/documents/DocumentsPanel";
import { FinancialsPanel } from "@/components/financials/FinancialsPanel";
import { RisksPanel } from "@/components/risks/RisksPanel";
import type { Deal } from "@/types/deal";
import type { DealDocument } from "@/types/document";

type DealWorkspaceTab = "overview" | "documents" | "ai" | "risks" | "financials";

function normalizeTab(tab: string | null): DealWorkspaceTab {
  if (tab === "documents" || tab === "ai" || tab === "risks" || tab === "financials") return tab;
  return "overview";
}

export function DealWorkspace({ deal, documents }: { deal: Deal; documents: DealDocument[] }) {
  const searchParams = useSearchParams();
  const [tab, setTab] = useState<DealWorkspaceTab>(normalizeTab(searchParams.get("tab")));

  useEffect(() => {
    setTab(normalizeTab(searchParams.get("tab")));
  }, [searchParams]);

  return (
    <div className="px-4 py-5 sm:px-6 lg:px-8">
      <Link className="mb-5 inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-signal" href="/">
        <ArrowLeft className="h-4 w-4" />
        Dashboard
      </Link>
      <div className="mb-6 border-b border-line pb-5">
        <p className="text-sm font-medium text-slate-500">Deal Workspace</p>
        <div className="mt-1 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div>
            <h2 className="text-2xl font-semibold text-ink">{deal.name}</h2>
            <p className="mt-1 text-sm text-slate-600">
              {deal.acquirer.name} acquiring {deal.target.name}
            </p>
          </div>
          <span className="w-fit rounded-full bg-blue-50 px-3 py-1 text-sm font-semibold text-signal ring-1 ring-blue-200">
            {deal.status}
          </span>
        </div>
      </div>

      <div className="mb-5 flex gap-2 border-b border-line">
        <button
          className={`border-b-2 px-3 py-3 text-sm font-semibold ${tab === "overview" ? "border-signal text-signal" : "border-transparent text-slate-500"}`}
          onClick={() => setTab("overview")}
          type="button"
        >
          Overview
        </button>
        <button
          className={`border-b-2 px-3 py-3 text-sm font-semibold ${tab === "documents" ? "border-signal text-signal" : "border-transparent text-slate-500"}`}
          onClick={() => setTab("documents")}
          type="button"
        >
          Documents
        </button>
        <button
          className={`border-b-2 px-3 py-3 text-sm font-semibold ${tab === "ai" ? "border-signal text-signal" : "border-transparent text-slate-500"}`}
          onClick={() => setTab("ai")}
          type="button"
        >
          AI Assistant
        </button>
        <button
          className={`border-b-2 px-3 py-3 text-sm font-semibold ${tab === "risks" ? "border-signal text-signal" : "border-transparent text-slate-500"}`}
          onClick={() => setTab("risks")}
          type="button"
        >
          Risks
        </button>
        <button
          className={`border-b-2 px-3 py-3 text-sm font-semibold ${tab === "financials" ? "border-signal text-signal" : "border-transparent text-slate-500"}`}
          onClick={() => setTab("financials")}
          type="button"
        >
          Financials
        </button>
      </div>

      {tab === "overview" && <DealOverview deal={deal} />}
      {tab === "documents" && <DocumentsPanel dealId={deal.id} initialDocuments={documents} />}
      {tab === "ai" && <AiAssistant dealId={deal.id} />}
      {tab === "risks" && <RisksPanel dealId={deal.id} />}
      {tab === "financials" && <FinancialsPanel dealId={deal.id} />}
    </div>
  );
}
