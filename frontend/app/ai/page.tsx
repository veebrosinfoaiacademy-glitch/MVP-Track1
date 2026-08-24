import { FeatureDealPicker } from "@/components/FeatureDealPicker";
import { getDeals } from "@/lib/api";

export default async function AiPage() {
  const dealResponse = await getDeals();

  return (
    <FeatureDealPicker
      actionLabel="Open assistant"
      deals={dealResponse.items}
      description="Choose a deal to ask questions against indexed documents and review cited source snippets."
      eyebrow="AI Document Intelligence"
      tab="ai"
      title="AI Assistant"
    />
  );
}
