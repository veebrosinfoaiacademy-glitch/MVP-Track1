import type { RiskSeverity } from "@/types/risk";

const styles: Record<RiskSeverity, string> = {
  High: "bg-red-50 text-danger ring-red-200",
  Medium: "bg-amber-50 text-warning ring-amber-200",
  Low: "bg-slate-100 text-slate-700 ring-slate-200"
};

export function RiskSeverityBadge({ severity }: { severity: RiskSeverity }) {
  return <span className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ring-1 ${styles[severity]}`}>{severity}</span>;
}
