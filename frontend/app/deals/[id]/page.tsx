import { notFound } from "next/navigation";

import { DealWorkspace } from "@/components/deal/DealWorkspace";
import { getDeal, getDealDocuments } from "@/lib/api";

export default async function DealPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const dealId = Number(id);
  if (!Number.isInteger(dealId) || dealId <= 0) notFound();

  try {
    const [deal, documents] = await Promise.all([getDeal(dealId), getDealDocuments(dealId)]);
    return <DealWorkspace deal={deal} documents={documents.items} />;
  } catch {
    notFound();
  }
}
