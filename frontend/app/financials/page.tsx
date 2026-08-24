import { FeatureDealPicker } from "@/components/FeatureDealPicker";
import { getDeals } from "@/lib/api";

export default async function FinancialsPage() {
  const dealResponse = await getDeals();

  return (
    <FeatureDealPicker
      actionLabel="Open analytics"
      deals={dealResponse.items}
      description="Choose a deal to upload financial datasets, map fields, preview data, and review analytics."
      eyebrow="Financial Analytics"
      tab="financials"
      title="Financial Analytics"
    />
  );
}
