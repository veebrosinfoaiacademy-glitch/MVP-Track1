"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

import type { Deal, DealMetrics } from "@/types/deal";

type Props = {
  initialDeals: Deal[];
  metrics: DealMetrics;
};

function formatCurrency(value?: string | null, currency = "USD") {
  const amount = Number(value ?? 0);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    notation: amount >= 1_000_000_000 ? "compact" : "standard",
    maximumFractionDigits: 1
  }).format(amount);
}

function statusClass(status: string) {
  if (status === "Completed") return "bg-emerald-50 text-success ring-emerald-200";
  if (status === "Active") return "bg-blue-50 text-signal ring-blue-200";
  return "bg-amber-50 text-warning ring-amber-200";
}

export function DealDashboard({ initialDeals, metrics }: Props) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("All");

  const deals = useMemo(() => {
    return initialDeals.filter((deal) => {
      const query = search.toLowerCase();
      const matchesSearch =
        !query ||
        deal.name.toLowerCase().includes(query) ||
        deal.acquirer.name.toLowerCase().includes(query) ||
        deal.target.name.toLowerCase().includes(query);
      const matchesStatus = status === "All" || deal.status === status;
      return matchesSearch && matchesStatus;
    });
  }, [initialDeals, search, status]);

  const chartData = deals.map((deal) => ({
    name: deal.target.name,
    value: Number(deal.deal_value ?? 0) / 1_000_000
  }));

  return (
    <div className="px-4 py-5 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-4 border-b border-line pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500">Phase 1 Dashboard</p>
          <h2 className="mt-1 text-2xl font-semibold text-ink">Deal Management</h2>
        </div>
        <div className="flex flex-col gap-3 sm:flex-row">
          <label className="relative block">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              className="h-10 w-full rounded-md border border-line bg-white pl-9 pr-3 text-sm outline-none ring-signal/20 focus:ring-4 sm:w-72"
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search deals"
              value={search}
            />
          </label>
          <select
            className="h-10 rounded-md border border-line bg-white px-3 text-sm outline-none ring-signal/20 focus:ring-4"
            onChange={(event) => setStatus(event.target.value)}
            value={status}
          >
            <option>All</option>
            <option>Active</option>
            <option>Completed</option>
          </select>
        </div>
      </div>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Metric label="Total Deals" value={metrics.total_deals.toString()} />
        <Metric label="Active Deals" value={metrics.active_deals.toString()} />
        <Metric label="Completed Deals" value={metrics.completed_deals.toString()} />
        <Metric label="Total Deal Value" value={formatCurrency(metrics.total_deal_value)} />
      </section>

      <section className="mt-6 grid gap-6 xl:grid-cols-[1fr_420px]">
        <div className="overflow-hidden rounded-lg border border-line bg-white">
          <div className="border-b border-line px-4 py-3">
            <h3 className="text-sm font-semibold text-ink">Recent Deals</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Deal</th>
                  <th className="px-4 py-3">Acquirer</th>
                  <th className="px-4 py-3">Target</th>
                  <th className="px-4 py-3">Value</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line bg-white">
                {deals.map((deal) => (
                  <tr className="group hover:bg-slate-50" key={deal.id}>
                    <td className="max-w-72 p-0 font-medium text-ink">
                      <Link className="block px-4 py-4 text-signal group-hover:underline" href={`/deals/${deal.id}`}>
                        {deal.name}
                      </Link>
                    </td>
                    <td className="p-0 text-slate-600">
                      <Link className="block px-4 py-4" href={`/deals/${deal.id}`}>{deal.acquirer.name}</Link>
                    </td>
                    <td className="p-0 text-slate-600">
                      <Link className="block px-4 py-4" href={`/deals/${deal.id}`}>{deal.target.name}</Link>
                    </td>
                    <td className="p-0 text-slate-600">
                      <Link className="block px-4 py-4" href={`/deals/${deal.id}`}>{formatCurrency(deal.deal_value, deal.currency)}</Link>
                    </td>
                    <td className="p-0 text-slate-600">
                      <Link className="block px-4 py-4" href={`/deals/${deal.id}`}>{deal.announcement_date ?? "TBD"}</Link>
                    </td>
                    <td className="p-0">
                      <Link className="block px-4 py-4" href={`/deals/${deal.id}`}>
                        <span className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ring-1 ${statusClass(deal.status)}`}>
                          {deal.status}
                        </span>
                      </Link>
                    </td>
                  </tr>
                ))}
                {!deals.length && (
                  <tr>
                    <td className="px-4 py-10 text-center text-slate-500" colSpan={6}>
                      No deals match the selected filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-lg border border-line bg-white p-4">
          <h3 className="mb-4 text-sm font-semibold text-ink">Deal Value by Target</h3>
          <div className="h-80">
            <ResponsiveContainer height="100%" width="100%">
              <BarChart data={chartData}>
                <CartesianGrid stroke="#e5e7eb" strokeDasharray="3 3" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} unit="M" />
                <Tooltip formatter={(value) => [`$${Number(value).toLocaleString()}M`, "Value"]} />
                <Bar dataKey="value" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-ink">{value}</p>
    </div>
  );
}
