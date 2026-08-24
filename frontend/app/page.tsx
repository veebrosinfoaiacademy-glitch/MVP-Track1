import { DealDashboard } from "@/components/DealDashboard";
import { getDealMetrics, getDeals } from "@/lib/api";

export default async function DashboardPage() {
  const [dealResponse, metrics] = await Promise.all([getDeals(), getDealMetrics()]);
  return <DealDashboard initialDeals={dealResponse.items} metrics={metrics} />;
}
