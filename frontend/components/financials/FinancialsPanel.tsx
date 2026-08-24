"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid } from "recharts";

import {
  deleteFinancialDataset,
  getFinancialComparison,
  getFinancialDatasets,
  getFinancialInsights,
  getFinancialPreview,
  getFinancialSummary,
  getFinancialTrend,
  updateFinancialMapping,
  uploadFinancialDataset
} from "@/lib/api";
import type { CanonicalFinancialField, FinancialDataset, FinancialInsights, FinancialPreview, FinancialSummary, FinancialTrend } from "@/types/financial";

const fields: Array<{ key: CanonicalFinancialField; label: string }> = [
  { key: "period", label: "Period" },
  { key: "company", label: "Company" },
  { key: "revenue", label: "Revenue" },
  { key: "gross_profit", label: "Gross Profit" },
  { key: "operating_income", label: "Operating Income" },
  { key: "net_income", label: "Net Income" },
  { key: "assets", label: "Assets" },
  { key: "liabilities", label: "Liabilities" },
  { key: "cash", label: "Cash" },
  { key: "debt", label: "Debt" }
];

export function FinancialsPanel({ dealId }: { dealId: number }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [datasets, setDatasets] = useState<FinancialDataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [mapping, setMapping] = useState<Partial<Record<CanonicalFinancialField, string>>>({});
  const [summary, setSummary] = useState<FinancialSummary | null>(null);
  const [revenueTrend, setRevenueTrend] = useState<FinancialTrend | null>(null);
  const [incomeTrend, setIncomeTrend] = useState<FinancialTrend | null>(null);
  const [preview, setPreview] = useState<FinancialPreview | null>(null);
  const [insights, setInsights] = useState<FinancialInsights | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    refreshDatasets();
  }, [dealId]);

  const selected = datasets.find((dataset) => dataset.id === selectedId) ?? null;
  const columns = selected?.column_metadata?.columns?.map((column) => column.name) ?? [];

  useEffect(() => {
    if (!selected) return;
    setMapping(selected.column_mapping ?? {});
    refreshAnalytics(selected.id);
  }, [selectedId]);

  async function refreshDatasets(selectId?: number) {
    setError(null);
    const response = await getFinancialDatasets(dealId);
    setDatasets(response.items);
    if (selectId) setSelectedId(selectId);
    else if (!selectedId && response.items[0]) setSelectedId(response.items[0].id);
  }

  async function refreshAnalytics(datasetId: number) {
    setSummary(null);
    setRevenueTrend(null);
    setIncomeTrend(null);
    setPreview(null);
    setInsights(null);
    const tasks = [
      getFinancialPreview(datasetId).then(setPreview).catch(() => null),
      getFinancialSummary(datasetId).then(setSummary).catch(() => null),
      getFinancialTrend(datasetId, "revenue").then(setRevenueTrend).catch(() => null),
      getFinancialTrend(datasetId, "net_income").then(setIncomeTrend).catch(() => null),
      getFinancialInsights(datasetId).then(setInsights).catch(() => null),
      getFinancialComparison(datasetId).catch(() => null)
    ];
    await Promise.all(tasks);
  }

  async function upload() {
    if (!file) {
      setError("Choose a CSV or XLSX file.");
      return;
    }
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      const dataset = await uploadFinancialDataset(dealId, file);
      setFile(null);
      if (inputRef.current) inputRef.current.value = "";
      setMessage("Financial dataset uploaded.");
      await refreshDatasets(dataset.id);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Upload failed.");
    } finally {
      setLoading(false);
    }
  }

  async function saveMapping() {
    if (!selected) return;
    setLoading(true);
    setError(null);
    try {
      const updated = await updateFinancialMapping(selected.id, mapping);
      setDatasets((current) => current.map((dataset) => (dataset.id === updated.id ? updated : dataset)));
      setMessage("Mapping saved.");
      await refreshAnalytics(updated.id);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to save mapping.");
    } finally {
      setLoading(false);
    }
  }

  async function removeDataset() {
    if (!selected || !window.confirm("Delete this financial dataset?")) return;
    await deleteFinancialDataset(selected.id);
    setSelectedId(null);
    await refreshDatasets();
  }

  return (
    <div className="grid gap-5">
      <div className="rounded-lg border border-line bg-white p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h3 className="text-base font-semibold text-ink">Financial Analytics</h3>
            <p className="mt-1 text-sm text-slate-500">Upload CSV/XLSX financial data, map columns, and calculate deterministic metrics.</p>
            {message && <p className="mt-2 text-sm text-success">{message}</p>}
            {error && <p className="mt-2 text-sm text-danger">{error}</p>}
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <input accept=".csv,.xlsx" className="text-sm" onChange={(event) => setFile(event.target.files?.item(0) ?? null)} ref={inputRef} type="file" />
            <button className="rounded-md bg-signal px-3 py-2 text-sm font-semibold text-white disabled:opacity-50" disabled={loading} onClick={upload}>
              {loading ? "Working..." : "Upload Dataset"}
            </button>
          </div>
        </div>
      </div>

      <div className="grid gap-4 rounded-lg border border-line bg-white p-4 md:grid-cols-[1fr_auto]">
        <label className="grid gap-1 text-sm">
          <span className="font-medium text-slate-500">Dataset</span>
          <select className="h-10 rounded-md border border-line bg-white px-3" value={selectedId ?? ""} onChange={(event) => setSelectedId(Number(event.target.value))}>
            <option value="">Select dataset</option>
            {datasets.map((dataset) => <option key={dataset.id} value={dataset.id}>{dataset.original_filename}</option>)}
          </select>
        </label>
        <button className="h-10 self-end rounded-md border border-line px-3 text-sm font-semibold text-danger disabled:opacity-50" disabled={!selected} onClick={removeDataset}>
          Delete Dataset
        </button>
      </div>

      {selected ? (
        <>
          <MappingPanel columns={columns} mapping={mapping} setMapping={setMapping} saveMapping={saveMapping} />
          <Kpis summary={summary} />
          <section className="grid gap-5 xl:grid-cols-2">
            <TrendCard title="Revenue Trend" trend={revenueTrend} />
            <TrendCard title="Net Income Trend" trend={incomeTrend} />
          </section>
          <Ratios summary={summary} />
          <Insights insights={insights} />
          <PreviewTable preview={preview} />
        </>
      ) : (
        <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">Upload or select a financial dataset.</div>
      )}
    </div>
  );
}

function MappingPanel({ columns, mapping, setMapping, saveMapping }: { columns: string[]; mapping: Partial<Record<CanonicalFinancialField, string>>; setMapping: (mapping: Partial<Record<CanonicalFinancialField, string>>) => void; saveMapping: () => void }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-ink">Column Mapping</h3>
        <button className="rounded-md bg-signal px-3 py-2 text-sm font-semibold text-white" onClick={saveMapping}>Save Mapping</button>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        {fields.map((field) => (
          <label className="grid gap-1 text-sm" key={field.key}>
            <span className="font-medium text-slate-500">{field.label}</span>
            <select className="h-10 rounded-md border border-line bg-white px-3" value={mapping[field.key] ?? ""} onChange={(event) => setMapping({ ...mapping, [field.key]: event.target.value || undefined })}>
              <option value="">Not mapped</option>
              {columns.map((column) => <option key={column}>{column}</option>)}
            </select>
          </label>
        ))}
      </div>
    </div>
  );
}

function Kpis({ summary }: { summary: FinancialSummary | null }) {
  const items = [
    ["Revenue", summary?.metrics.revenue],
    ["Net Income", summary?.metrics.net_income],
    ["Assets", summary?.metrics.assets],
    ["Liabilities", summary?.metrics.liabilities]
  ];
  return (
    <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {items.map(([label, metric]) => <Metric key={label as string} label={label as string} value={metric && typeof metric === "object" ? metric.latest : null} />)}
    </section>
  );
}

function Metric({ label, value }: { label: string; value?: number | null }) {
  return <div className="rounded-lg border border-line bg-white p-4"><p className="text-sm font-medium text-slate-500">{label}</p><p className="mt-2 text-2xl font-semibold text-ink">{value == null ? "N/A" : value.toLocaleString()}</p></div>;
}

function TrendCard({ title, trend }: { title: string; trend: FinancialTrend | null }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <h3 className="mb-4 text-sm font-semibold text-ink">{title}</h3>
      {trend?.data.length ? (
        <div className="h-72"><ResponsiveContainer height="100%" width="100%"><LineChart data={trend.data}><CartesianGrid stroke="#e5e7eb" strokeDasharray="3 3" /><XAxis dataKey="period" /><YAxis /><Tooltip /><Line dataKey="value" stroke="#2563eb" strokeWidth={2} /></LineChart></ResponsiveContainer></div>
      ) : <p className="text-sm text-slate-500">Map the required metric and period columns to render this chart.</p>}
    </div>
  );
}

function Ratios({ summary }: { summary: FinancialSummary | null }) {
  const ratios = summary?.ratios ?? {};
  return <section className="grid gap-4 md:grid-cols-3"><Metric label="Net Margin" value={ratioPercent(ratios.net_margin)} /><Metric label="Debt / Assets" value={ratioPercent(ratios.debt_to_assets)} /><Metric label="Liabilities / Assets" value={ratioPercent(ratios.liabilities_to_assets)} /></section>;
}

function ratioPercent(value?: number | null) {
  return value == null ? null : Number((value * 100).toFixed(1));
}

function Insights({ insights }: { insights: FinancialInsights | null }) {
  return <div className="rounded-lg border border-line bg-white p-4"><h3 className="text-sm font-semibold text-ink">Financial Insights</h3>{insights?.insights.length ? <ul className="mt-3 grid gap-2 text-sm text-slate-700">{insights.insights.map((insight) => <li key={insight}>{insight}</li>)}</ul> : <p className="mt-3 text-sm text-slate-500">No deterministic insights available from the current mapping.</p>}</div>;
}

function PreviewTable({ preview }: { preview: FinancialPreview | null }) {
  if (!preview) return <div className="rounded-lg border border-line bg-white p-4 text-sm text-slate-500">Preview unavailable.</div>;
  return (
    <div className="overflow-hidden rounded-lg border border-line bg-white">
      <div className="border-b border-line px-4 py-3"><h3 className="text-sm font-semibold text-ink">Data Preview</h3><p className="text-xs text-slate-500">{preview.total_rows} rows</p></div>
      <div className="overflow-x-auto"><table className="min-w-full divide-y divide-line text-sm"><thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500"><tr>{preview.columns.map((column) => <th className="px-4 py-3" key={column}>{column}</th>)}</tr></thead><tbody className="divide-y divide-line">{preview.rows.map((row, index) => <tr key={index}>{preview.columns.map((column) => <td className="px-4 py-3 text-slate-700" key={column}>{String(row[column] ?? "")}</td>)}</tr>)}</tbody></table></div>
    </div>
  );
}
