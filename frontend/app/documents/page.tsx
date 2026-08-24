import { FeatureDealPicker } from "@/components/FeatureDealPicker";
import { getDeals } from "@/lib/api";

export default async function DocumentsPage() {
  const dealResponse = await getDeals();

  return (
    <FeatureDealPicker
      actionLabel="Open documents"
      deals={dealResponse.items}
      description="Choose a deal to upload, preview, index, download, or delete its documents."
      eyebrow="Document Management"
      tab="documents"
      title="Documents"
    />
  );
}
