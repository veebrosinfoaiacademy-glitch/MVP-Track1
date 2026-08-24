import Link from "next/link";
import { ArrowRight } from "lucide-react";

import type { Deal } from "@/types/deal";

type FeatureDealPickerProps = {
  actionLabel: string;
  description: string;
  deals: Deal[];
  eyebrow: string;
  tab: "documents" | "ai" | "risks" | "financials";
  title: string;
};

export function FeatureDealPicker({ actionLabel, description, deals, eyebrow, tab, title }: FeatureDealPickerProps) {
  return (
    <div className="px-4 py-5 sm:px-6 lg:px-8">
      <div className="mb-6 border-b border-line pb-5">
        <p className="text-sm font-medium text-slate-500">{eyebrow}</p>
        <h2 className="mt-1 text-2xl font-semibold text-ink">{title}</h2>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">{description}</p>
      </div>

      <section className="grid gap-4 xl:grid-cols-3">
        {deals.map((deal) => (
          <Link
            className="group rounded-lg border border-line bg-white p-4 transition hover:border-blue-200 hover:bg-blue-50/40"
            href={`/deals/${deal.id}?tab=${tab}`}
            key={deal.id}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-base font-semibold text-ink group-hover:text-signal">{deal.name}</h3>
                <p className="mt-2 text-sm text-slate-600">
                  {deal.acquirer.name} acquiring {deal.target.name}
                </p>
              </div>
              <ArrowRight className="mt-1 h-4 w-4 shrink-0 text-slate-400 group-hover:text-signal" />
            </div>
            <div className="mt-4 flex items-center justify-between gap-3 text-sm">
              <span className="rounded-full bg-slate-100 px-2 py-1 font-medium text-slate-600">{deal.status}</span>
              <span className="font-semibold text-signal">{actionLabel}</span>
            </div>
          </Link>
        ))}
      </section>
    </div>
  );
}
