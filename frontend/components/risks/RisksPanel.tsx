"use client";

import { useEffect, useMemo, useState } from "react";
import { Trash2 } from "lucide-react";

import { RiskDetail } from "@/components/risks/RiskDetail";
import { RiskSeverityBadge } from "@/components/risks/RiskSeverityBadge";
import { analyzeDealRisks, deleteRisk, getDealRisks, updateRisk } from "@/lib/api";
import type { Risk, RiskCategory, RiskSeverity, RiskStatus } from "@/types/risk";

const severities: Array<RiskSeverity | "All"> = ["All", "High", "Medium", "Low"];
const statuses: Array<RiskStatus | "All"> = ["All", "Open", "Reviewed", "Accepted", "Mitigated"];
const categories: Array<RiskCategory | "All"> = ["All", "Legal", "Financial", "Regulatory", "Operational", "Commercial", "Tax", "Compliance", "Other"];

export function RisksPanel({ dealId }: { dealId: number }) {
  const [risks, setRisks] = useState<Risk[]>([]);
  const [severity, setSeverity] = useState<RiskSeverity | "All">("All");
  const [category, setCategory] = useState<RiskCategory | "All">("All");
  const [status, setStatus] = useState<RiskStatus | "All">("All");
  const [selected, setSelected] = useState<Risk | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadRisks();
  }, [dealId, severity, category, status]);

  async function loadRisks() {
    setIsLoading(true);
    setError(null);
    try {
      const response = await getDealRisks(dealId, { severity, category, status });
      setRisks(response.items);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to load risks.");
    } finally {
      setIsLoading(false);
    }
  }

  async function analyzeDeal() {
    setIsAnalyzing(true);
    setError(null);
    setMessage(null);
    try {
      const response = await analyzeDealRisks(dealId);
      setMessage(
        `Analyzed ${response.documents_analyzed} documents. Created ${response.risks_created}, skipped ${response.risks_skipped}.`
      );
      await loadRisks();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Risk analysis failed.");
    } finally {
      setIsAnalyzing(false);
    }
  }

  async function changeStatus(risk: Risk, nextStatus: RiskStatus) {
    setError(null);
    try {
      const updated = await updateRisk(risk.id, { status: nextStatus });
      setRisks((current) => current.map((item) => (item.id === risk.id ? updated : item)));
      if (selected?.id === risk.id) setSelected(updated);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to update risk status.");
    }
  }

  async function removeRisk(risk: Risk) {
    if (!window.confirm("Delete this risk?")) return;
    setError(null);
    try {
      await deleteRisk(risk.id);
      setRisks((current) => current.filter((item) => item.id !== risk.id));
      if (selected?.id === risk.id) setSelected(null);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to delete risk.");
    }
  }

  const metrics = useMemo(
    () => ({
      total: risks.length,
      high: risks.filter((risk) => risk.severity === "High").length,
      medium: risks.filter((risk) => risk.severity === "Medium").length,
      low: risks.filter((risk) => risk.severity === "Low").length
    }),
    [risks]
  );

  return (
    <div className="grid gap-5">
      <div className="flex flex-col gap-3 rounded-lg border border-line bg-white p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h3 className="text-sm font-semibold text-ink">Risk Intelligence</h3>
          <p className="mt-1 text-sm text-slate-500">Analyze processed deal documents and review extracted risk records.</p>
          {message && <p className="mt-2 text-sm text-success">{message}</p>}
          {error && <p className="mt-2 text-sm text-danger">{error}</p>}
        </div>
        <button className="rounded-md bg-signal px-3 py-2 text-sm font-semibold text-white disabled:opacity-50" disabled={isAnalyzing} onClick={analyzeDeal}>
          {isAnalyzing ? "Analyzing..." : "Analyze All Deal Documents"}
        </button>
      </div>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Metric label="Total Risks" value={metrics.total} />
        <Metric label="High Risks" value={metrics.high} />
        <Metric label="Medium Risks" value={metrics.medium} />
        <Metric label="Low Risks" value={metrics.low} />
      </section>

      <div className="flex flex-col gap-3 rounded-lg border border-line bg-white p-4 md:flex-row">
        <Select label="Severity" value={severity} values={severities} onChange={(value) => setSeverity(value as RiskSeverity | "All")} />
        <Select label="Category" value={category} values={categories} onChange={(value) => setCategory(value as RiskCategory | "All")} />
        <Select label="Status" value={status} values={statuses} onChange={(value) => setStatus(value as RiskStatus | "All")} />
      </div>

      <div className="overflow-hidden rounded-lg border border-line bg-white">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {isLoading && (
                <tr>
                  <td className="px-4 py-10 text-center text-slate-500" colSpan={8}>Loading risks...</td>
                </tr>
              )}
              {!isLoading && risks.map((risk) => (
                <tr className="hover:bg-slate-50" key={risk.id}>
                  <td className="px-4 py-4"><RiskSeverityBadge severity={risk.severity} /></td>
                  <td className="px-4 py-4 text-slate-600">{risk.category}</td>
                  <td className="max-w-80 px-4 py-4">
                    <button className="font-medium text-signal hover:underline" onClick={() => setSelected(risk)}>{risk.title}</button>
                  </td>
                  <td className="px-4 py-4 text-slate-600">{risk.document_filename ?? "Unknown"}</td>
                  <td className="px-4 py-4">
                    <select className="rounded-md border border-line bg-white px-2 py-1 text-sm" value={risk.status} onChange={(event) => changeStatus(risk, event.target.value as RiskStatus)}>
                      {statuses.filter((item) => item !== "All").map((item) => <option key={item}>{item}</option>)}
                    </select>
                  </td>
                  <td className="px-4 py-4 text-slate-600">{risk.analysis_confidence ? Number(risk.analysis_confidence).toFixed(2) : "N/A"}</td>
                  <td className="px-4 py-4 text-slate-600">{new Date(risk.created_at).toLocaleDateString()}</td>
                  <td className="px-4 py-4">
                    <button className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-line text-danger hover:bg-red-50" onClick={() => removeRisk(risk)} title="Delete risk">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
              {!isLoading && !risks.length && (
                <tr>
                  <td className="px-4 py-10 text-center text-slate-500" colSpan={8}>No risks match the selected filters.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
      {selected && <RiskDetail risk={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-ink">{value}</p>
    </div>
  );
}

function Select({ label, value, values, onChange }: { label: string; value: string; values: string[]; onChange: (value: string) => void }) {
  return (
    <label className="grid gap-1 text-sm">
      <span className="font-medium text-slate-500">{label}</span>
      <select className="h-10 rounded-md border border-line bg-white px-3 text-sm outline-none ring-signal/20 focus:ring-4" value={value} onChange={(event) => onChange(event.target.value)}>
        {values.map((item) => <option key={item}>{item}</option>)}
      </select>
    </label>
  );
}
