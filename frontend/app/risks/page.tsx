import { FeatureDealPicker } from "@/components/FeatureDealPicker";
import { getDeals } from "@/lib/api";

export default async function RisksPage() {
  const dealResponse = await getDeals();

  return (
    <FeatureDealPicker
      actionLabel="Open risks"
      deals={dealResponse.items}
      description="Choose a deal to analyze documents for risks, filter findings, update severity, and manage status."
      eyebrow="Risk Intelligence"
      tab="risks"
      title="Risks"
    />
  );
}
