import type { Deal } from "@/types/deal";

function formatCurrency(value?: string | null, currency = "USD") {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    notation: "compact",
    maximumFractionDigits: 1
  }).format(Number(value ?? 0));
}

export function DealOverview({ deal }: { deal: Deal }) {
  const fields = [
    ["Acquirer", deal.acquirer.name],
    ["Target", deal.target.name],
    ["Deal Value", formatCurrency(deal.deal_value, deal.currency)],
    ["Status", deal.status],
    ["Announcement Date", deal.announcement_date ?? "TBD"],
    ["Deal Type", deal.deal_type ?? "Not specified"]
  ];

  return (
    <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {fields.map(([label, value]) => (
        <div className="rounded-lg border border-line bg-white p-4" key={label}>
          <p className="text-sm font-medium text-slate-500">{label}</p>
          <p className="mt-2 text-base font-semibold text-ink">{value}</p>
        </div>
      ))}
      <div className="rounded-lg border border-line bg-white p-4 md:col-span-2 xl:col-span-3">
        <p className="text-sm font-medium text-slate-500">Description</p>
        <p className="mt-2 text-sm leading-6 text-slate-700">{deal.description ?? "No description available."}</p>
      </div>
    </section>
  );
}
