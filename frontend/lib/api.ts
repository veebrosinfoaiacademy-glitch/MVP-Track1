import type { DealListResponse, DealMetrics } from "@/types/deal";
import type { AiStatus, ChatResponse } from "@/types/chat";
import type { DocumentDetail, DocumentIndexResponse, DocumentListResponse, DocumentUploadResponse } from "@/types/document";
import type { DealRiskAnalysisResponse, Risk, RiskCategory, RiskListResponse, RiskSeverity, RiskStatus } from "@/types/risk";
import type {
  CanonicalFinancialField,
  FinancialComparison,
  FinancialDataset,
  FinancialDatasetListResponse,
  FinancialInsights,
  FinancialPreview,
  FinancialSummary,
  FinancialTrend
} from "@/types/financial";

const API_ORIGIN = (
  process.env.NEXT_PUBLIC_API_URL ??
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");
const API_BASE_URL = `${API_ORIGIN}/api`;

async function request<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" }
  });

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

async function mutation<T>(path: string, init: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store"
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `API request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export async function getDeals(searchParams?: { search?: string; status?: string }) {
  const params = new URLSearchParams();
  if (searchParams?.search) params.set("search", searchParams.search);
  if (searchParams?.status) params.set("status", searchParams.status);
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return request<DealListResponse>(`/deals${suffix}`);
}

export async function getDealMetrics() {
  return request<DealMetrics>("/deals/metrics");
}

export async function getDeal(id: number) {
  return request<import("@/types/deal").Deal>(`/deals/${id}`);
}

export async function getDealDocuments(dealId: number) {
  return request<DocumentListResponse>(`/documents/deal/${dealId}`);
}

export async function getDocument(documentId: number) {
  return request<DocumentDetail>(`/documents/${documentId}`);
}

export async function uploadDocument(dealId: number, file: File) {
  const formData = new FormData();
  formData.set("deal_id", String(dealId));
  formData.set("file", file);
  return mutation<DocumentUploadResponse>("/documents/upload", {
    method: "POST",
    body: formData
  });
}

export async function deleteDocument(documentId: number) {
  return mutation<{ success: boolean; message: string }>(`/documents/${documentId}`, {
    method: "DELETE"
  });
}

export function documentDownloadUrl(documentId: number) {
  return `${API_BASE_URL}/documents/${documentId}/download`;
}

export async function indexDocument(documentId: number) {
  return mutation<DocumentIndexResponse>(`/documents/${documentId}/index`, {
    method: "POST"
  });
}

export async function indexDealDocuments(dealId: number) {
  return mutation<DocumentIndexResponse[]>(`/deals/${dealId}/index`, {
    method: "POST"
  });
}

export async function askDealQuestion(dealId: number, question: string) {
  return mutation<ChatResponse>("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ deal_id: dealId, question })
  });
}

export async function getAiStatus() {
  return request<AiStatus>("/ai/status");
}

export async function getDealRisks(
  dealId: number,
  filters?: { severity?: RiskSeverity | "All"; category?: RiskCategory | "All"; status?: RiskStatus | "All" }
) {
  const params = new URLSearchParams();
  if (filters?.severity && filters.severity !== "All") params.set("severity", filters.severity);
  if (filters?.category && filters.category !== "All") params.set("category", filters.category);
  if (filters?.status && filters.status !== "All") params.set("status", filters.status);
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return request<RiskListResponse>(`/risks/deal/${dealId}${suffix}`);
}

export async function analyzeDealRisks(dealId: number) {
  return mutation<DealRiskAnalysisResponse>(`/risks/analyze/deal/${dealId}`, {
    method: "POST"
  });
}

export async function analyzeDocumentRisks(documentId: number) {
  return mutation<{ document_id: number; risks_created: number; risks_skipped: number; status: string; errors: string[] }>(
    `/risks/analyze/document/${documentId}`,
    { method: "POST" }
  );
}

export async function updateRisk(riskId: number, payload: { status?: RiskStatus; severity?: RiskSeverity }) {
  return mutation<Risk>(`/risks/${riskId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
}

export async function deleteRisk(riskId: number) {
  return mutation<{ success: boolean; message: string }>(`/risks/${riskId}`, {
    method: "DELETE"
  });
}

export async function getFinancialDatasets(dealId: number) {
  return request<FinancialDatasetListResponse>(`/financials/deal/${dealId}`);
}

export async function uploadFinancialDataset(dealId: number, file: File) {
  const formData = new FormData();
  formData.set("deal_id", String(dealId));
  formData.set("file", file);
  return mutation<FinancialDataset>("/financials/upload", {
    method: "POST",
    body: formData
  });
}

export async function createFinancialDatasetFromDocument(documentId: number) {
  return mutation<FinancialDataset>(`/financials/from-document/${documentId}`, { method: "POST" });
}

export async function updateFinancialMapping(datasetId: number, mapping: Partial<Record<CanonicalFinancialField, string>>) {
  return mutation<FinancialDataset>(`/financials/${datasetId}/mapping`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(mapping)
  });
}

export async function deleteFinancialDataset(datasetId: number) {
  return mutation<{ success: boolean; message: string }>(`/financials/${datasetId}`, { method: "DELETE" });
}

export async function getFinancialPreview(datasetId: number) {
  return request<FinancialPreview>(`/financials/${datasetId}/preview`);
}

export async function getFinancialSummary(datasetId: number) {
  return request<FinancialSummary>(`/financials/${datasetId}/summary`);
}

export async function getFinancialTrend(datasetId: number, metric: string) {
  return request<FinancialTrend>(`/financials/${datasetId}/trends?metric=${encodeURIComponent(metric)}`);
}

export async function getFinancialComparison(datasetId: number) {
  return request<FinancialComparison>(`/financials/${datasetId}/comparison`);
}

export async function getFinancialInsights(datasetId: number) {
  return request<FinancialInsights>(`/financials/${datasetId}/insights`);
}
